#!/usr/bin/env python3
"""发布前验证本仓插件清单、Skill 和来源声明。"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
core = json.loads((ROOT / 'plugin.json').read_text(encoding='utf-8'))
name = core['name']
version = core['version']
assert re.fullmatch(r'0|[1-9]\d*', version.split('.')[0]) and re.fullmatch(r'\d+\.\d+\.\d+', version), version
assert core['$schema'] == 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json'
for rel in ('kimi.plugin.json', '.codex-plugin/plugin.json', '.claude-plugin/plugin.json', '.zcode-plugin/plugin.json'):
    item = json.loads((ROOT / rel).read_text(encoding='utf-8'))
    assert item['name'] == name and item['version'] == version and item['description'] == core['description'], rel
market = json.loads((ROOT / '.agents/plugins/marketplace.json').read_text(encoding='utf-8'))
assert len(market['plugins']) == 1
entry = market['plugins'][0]
assert entry['name'] == name and entry['version'] == version and entry['description'] == core['description']
assert entry['source'] == {'source': 'url', 'url': f'https://github.com/full-work-plugins/{name}-plugin.git', 'ref': f'v{version}'}
assert (ROOT / 'assets/logo.png').is_file()
assert entry['icon'].endswith(f'@v{version}/assets/logo.png')
for suffix in ('setup', 'use'):
    skill = f'{name}-{suffix}'
    text = (ROOT / 'skills' / skill / 'SKILL.md').read_text(encoding='utf-8')
    assert re.search(rf'^name: {re.escape(skill)}$', text, re.M), skill
    assert len(text.splitlines()) < 500
    for command in ('auth show --help', 'auth show --status', 'auth show --auth-status'):
        assert f'wecom-cli {command}' in text, (skill, command)
    assert 'unauthorized' in text and '`authorized`' in text, skill
    if suffix == 'setup':
        for command in ('auth --help', 'auth init --help', 'init --help', 'init --noninteractive'):
            assert f'wecom-cli {command}' in text, (skill, command)
    else:
        # 对照企微 CLI 0.1.9 的普通文档方法定义，防止示例误用不支持的检索命令。
        assert 'wecom-cli doc search --json' not in text
        assert 'wecom-cli doc get_doc_content --schema' in text
        examples = re.findall(r"^ +wecom-cli doc get_doc_content --json '([^']+)'$", text, re.M)
        assert len(examples) == 2, '需要首查和续查两个示例'
        first, followup = map(json.loads, examples)
        assert set(first) == {'docid', 'type'} and first['docid'] and first['type'] == 2
        assert followup.get('task_id') and followup == {**first, 'task_id': followup['task_id']}
        assert 'task_done=false' in text and 'task_done=true' in text
notice = (ROOT / 'THIRD-PARTY-NOTICES.md').read_text(encoding='utf-8')
assert 'zai-org/zcode-plugins' in notice and '0cc58d6' in notice
source = json.loads((ROOT / 'zcode.lock.json').read_text(encoding='utf-8'))
assert source['commit'] in notice and source['path'] == f'plugins/{name}'
for rel in ('package.json', 'dsh/package.json', 'gemini-extension.json', '.antigravity-plugin/plugin.json',
            '.cursor-plugin/plugin.json', '.trae-plugin/plugin.json', '.codebuddy-plugin/plugin.json'):
    host = json.loads((ROOT / rel).read_text(encoding='utf-8'))
    assert host['name'] == name and host['version'] == version, rel
print(f'{name} v{version}: package validated')
