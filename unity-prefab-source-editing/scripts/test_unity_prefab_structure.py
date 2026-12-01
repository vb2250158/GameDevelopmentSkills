import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path

import pytest


spec = importlib.util.spec_from_file_location('prefab_cli', Path(__file__).with_name('unity_prefab_yaml.py'))
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)

BASE = '''%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!1 &1
GameObject:
  m_Component:
  - component: {fileID: 2}
  m_Name: Letter
--- !u!224 &2
RectTransform:
  m_GameObject: {fileID: 1}
  m_Father: {fileID: 0}
  m_Children: []
'''
GUID = 'a' * 32


def request(tmp_path, source=BASE):
    path = tmp_path / 'Letter.prefab'
    path.write_bytes(source.encode('ascii'))
    return path, {'expectedSha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                  'expectedAnchors': ['1', '2'], 'removeAnchors': [], 'addDocuments': [], 'edits': []}


def apply(tmp_path, path, manifest, write=False, ack=True):
    plan = tmp_path / 'structure.json'
    plan.write_text(json.dumps(manifest), encoding='utf-8')
    args = argparse.Namespace(path=str(path), manifest=str(plan), write=write,
                              ack_source_edit=ack, backup_dir=str(tmp_path / 'backup'))
    with contextlib.redirect_stdout(io.StringIO()):
        return cli.command_apply_structure(args)


def document(anchor, class_name, fields, stripped=False):
    ids = {'MonoBehaviour': '114', 'PrefabInstance': '1001', 'GameObject': '1', 'RectTransform': '224'}
    return {'anchor': str(anchor), 'className': class_name, 'classId': ids[class_name],
            'extraAnchorData': 'stripped' if stripped else '', 'fields': fields}


def add_nested_ui(manifest):
    manifest['edits'] = [
        {'anchor': '1', 'field': 'm_Component', 'value': [{'component': {'fileID': '2'}}, {'component': {'fileID': '4'}}]},
        {'anchor': '2', 'field': 'm_Children', 'value': [{'fileID': '21'}]},
    ]
    identity = {'m_CorrespondingSourceObject': {'fileID': '100', 'guid': GUID, 'type': '3'},
                'm_PrefabInstance': {'fileID': '30'}, 'm_PrefabAsset': {'fileID': '0'}}
    manifest['addDocuments'] = [
        document(4, 'MonoBehaviour', {'m_GameObject': {'fileID': '1'}, 'm_Script': {'fileID': '11500000', 'guid': GUID, 'type': '3'},
                                      'body': {'fileID': '22'}}),
        document(30, 'PrefabInstance', {'m_SourcePrefab': {'fileID': '100100000', 'guid': GUID, 'type': '3'},
                                        'm_Modification': {'m_TransformParent': {'fileID': '2'}, 'm_Modifications': [],
                                                           'm_AddedComponents': [], 'm_AddedGameObjects': []}}),
        document(20, 'GameObject', dict(identity), True),
        document(21, 'RectTransform', dict(identity, m_GameObject={'fileID': '20'}), True),
        document(22, 'MonoBehaviour', dict(identity, m_GameObject={'fileID': '20'}), True),
    ]


def test_add_nested_components_dry_run_then_write_and_remove(tmp_path):
    path, manifest = request(tmp_path)
    original = path.read_bytes()
    add_nested_ui(manifest)
    assert apply(tmp_path, path, manifest) == 0
    assert path.read_bytes() == original
    assert apply(tmp_path, path, manifest, write=True) == 0
    added = path.read_bytes()
    assert b'&21 stripped' in added
    assert cli.validate_structure(path, cli.load_document(path))['valid']
    assert len(list((tmp_path / 'backup').iterdir())) == 1
    removal = {'expectedSha256': hashlib.sha256(added).hexdigest(),
               'expectedAnchors': ['1', '2', '4', '30', '20', '21', '22'],
               'removeAnchors': ['4', '30', '20', '21', '22'], 'addDocuments': [],
               'edits': [{'anchor': '1', 'field': 'm_Component', 'value': [{'component': {'fileID': '2'}}]},
                         {'anchor': '2', 'field': 'm_Children', 'value': []}]}
    assert apply(tmp_path, path, removal, write=True) == 0
    assert path.read_bytes() == original


@pytest.mark.parametrize('failure', ['duplicate', 'missing', 'ownership', 'owner_type', 'parent', 'instance', 'source', 'source_guid', 'script', 'class'])
def test_invalid_relationships_do_not_write(tmp_path, failure):
    path, manifest = request(tmp_path)
    original = path.read_bytes()
    add_nested_ui(manifest)
    if failure == 'duplicate':
        manifest['addDocuments'][0]['anchor'] = '1'
    elif failure == 'missing':
        manifest['addDocuments'][0]['fields']['body']['fileID'] = '999'
    elif failure == 'ownership':
        manifest['addDocuments'][0]['fields']['m_GameObject']['fileID'] = '20'
    elif failure == 'owner_type':
        manifest['addDocuments'][0]['fields']['m_GameObject']['fileID'] = '2'
    elif failure == 'parent':
        manifest['addDocuments'][3]['fields']['m_Father'] = {'fileID': '4'}
    elif failure == 'instance':
        manifest['addDocuments'][3]['fields']['m_PrefabInstance']['fileID'] = '4'
    elif failure == 'source':
        del manifest['addDocuments'][1]['fields']['m_SourcePrefab']['guid']
    elif failure == 'source_guid':
        manifest['addDocuments'][3]['fields']['m_CorrespondingSourceObject']['guid'] = 'b' * 32
    elif failure == 'script':
        del manifest['addDocuments'][0]['fields']['m_Script']['guid']
    elif failure == 'class':
        manifest['addDocuments'][0]['classId'] = '1'
    with pytest.raises(SystemExit):
        apply(tmp_path, path, manifest, write=True)
    assert path.read_bytes() == original
    assert not (tmp_path / 'backup').exists()


@pytest.mark.parametrize('failure', ['stale_hash', 'inventory', 'remove_live', 'ack'])
def test_source_guards_and_dangling_removal_do_not_write(tmp_path, failure):
    path, manifest = request(tmp_path)
    original = path.read_bytes()
    if failure == 'stale_hash':
        manifest['expectedSha256'] = '0' * 64
    elif failure == 'inventory':
        manifest['expectedAnchors'] = ['1']
    elif failure == 'remove_live':
        manifest['removeAnchors'] = ['2']
    with pytest.raises(SystemExit):
        apply(tmp_path, path, manifest, write=True, ack=failure != 'ack')
    assert path.read_bytes() == original
