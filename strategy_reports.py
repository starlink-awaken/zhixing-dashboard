"""Pure, bounded observatory history and reports; no operational write authority.

History is hourly last-observation sampling, not a business event ledger and not
a continuous value evidence window. Persistence belongs to refresh's own lock.
"""
from __future__ import annotations
import copy
import hashlib
import json
import math
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

SCHEMA = 'strategic-history/v1'
LOCAL = ZoneInfo('Asia/Shanghai')
UNKNOWN = ('UNPROVABLE', 'UNMEASURED', 'UNKNOWN', 'STALE', 'UNAVAILABLE', 'NOT_PROVEN', 'NO_DATA')


def _dt(value):
    stamp = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    if stamp.tzinfo is None:
        raise ValueError('timezone required')
    return stamp.astimezone(timezone.utc)


def _number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


def _refs(strategy):
    return [{k: s.get(k) for k in ('id', 'path', 'sha256', 'hash_scope', 'sha256_scope', 'digest_basis',
                                 'partial', 'observed_at', 'status')}
            for s in strategy.get('source_states', [])[:500] if isinstance(s, dict)]


def _digest_scope(source):
    scope = source.get('hash_scope') or source.get('sha256_scope') or source.get('digest_basis')
    if not scope:
        return '范围未声明'
    text = str(scope)
    return text + ('（仅前缀，非全文件摘要）' if text.startswith('prefix') else '')


def _measurement(metric):
    state = str(metric.get('verdict', 'UNPROVABLE')).upper()
    value = None if any(word in state for word in UNKNOWN) else _number(metric.get('current'))
    definition = {k: metric.get(k) for k in ('id', 'title', 'category', 'dimension', 'unit', 'target',
                                           'operator', 'metric_version', 'exclusions', 'denominator_scope')}
    signature = hashlib.sha256(json.dumps(definition, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()
    return {'current': value, 'unit': metric.get('unit'), 'verdict': metric.get('verdict'),
            'title': metric.get('title', metric.get('id')), 'signature': signature,
            'category': metric.get('category'), 'observed_at': metric.get('observed_at')}


def _validate_history(history):
    """Reject the whole persisted artifact when any point is semantically corrupt."""
    if not isinstance(history, list):
        raise ValueError('history points must be a list')
    for item in history:
        if not isinstance(item, dict) or item.get('schema') != SCHEMA:
            raise ValueError('history point schema mismatch')
        observed_at = item.get('observed_at')
        if not isinstance(observed_at, str):
            raise ValueError('history timestamp type mismatch')
        item_stamp = _dt(observed_at)
        local = item_stamp.astimezone(LOCAL)
        expected = {'bucket': local.strftime('%Y-%m-%dT%H:00%z'),
                    'day': local.date().isoformat(),
                    'week': f'{local.isocalendar().year}-W{local.isocalendar().week:02d}'}
        if any(not isinstance(item.get(k), str) or item.get(k) != value for k, value in expected.items()):
            raise ValueError('history period identity mismatch')
        metrics = item.get('metrics')
        if not isinstance(metrics, dict) or any(not isinstance(k, str) or not isinstance(v, dict)
                                                for k, v in metrics.items()):
            raise ValueError('history metric mapping mismatch')


def update_history(history, strategy, observed_at, max_points=2160):
    """Keep one real latest point per local hour, at most 90 days / max_points."""
    _validate_history(history)
    stamp = _dt(observed_at)
    local = stamp.astimezone(LOCAL)
    bucket = local.strftime('%Y-%m-%dT%H:00%z')
    point = {'schema': SCHEMA, 'bucket': bucket, 'day': local.date().isoformat(),
             'week': f'{local.isocalendar().year}-W{local.isocalendar().week:02d}',
             'observed_at': stamp.isoformat(), 'source_observed_at': strategy.get('observed_at'),
             'generation_id': strategy.get('generation_id'),
             'projection_state': strategy.get('state', 'UNPROVABLE'),
             'metrics': {str(m['id']): _measurement(m) for m in strategy.get('metrics', [])[:100]
                         if isinstance(m, dict) and m.get('id')},
             'gap_count': len(strategy.get('trace', {}).get('gaps', [])),
             'issue_count': len(strategy.get('records', {}).get('issues', [])),
             'proposal_keys': [p['candidate_key'] for p in strategy.get('proposals', [])[:100]
                               if isinstance(p, dict) and p.get('candidate_key')],
             'source_refs': _refs(strategy)[:30]}
    retained = {}
    for item in history:
        item_stamp = _dt(item['observed_at'])
        if item_stamp < stamp - timedelta(days=90):
            continue
        old = retained.get(item.get('bucket'))
        if old is None or item_stamp > _dt(old['observed_at']):
            retained[item['bucket']] = copy.deepcopy(item)
    old = retained.get(bucket)
    if old is None or stamp >= _dt(old['observed_at']):
        retained[bucket] = point
    return sorted(retained.values(), key=lambda x: x['observed_at'])[-max(1, int(max_points)):]


def _changes(points):
    if len(points) < 2:
        return []
    first, last = points[0].get('metrics', {}), points[-1].get('metrics', {})
    changes = []
    for key, latest in last.items():
        old = first.get(key, {})
        a, b = _number(old.get('current')), _number(latest.get('current'))
        if a is None or b is None or old.get('signature') != latest.get('signature') or a == b:
            continue
        changes.append({'metric_id': key, 'title': latest.get('title', key), 'before': a,
                        'after': b, 'delta': b - a, 'unit': latest.get('unit'),
                        'category': latest.get('category'), 'scope': 'sampled-observatory-change-not-causal-effect'})
    return changes[:40]


def _report(strategy, points, kind, period, observed_at, phase=None):
    days = sorted({p['day'] for p in points})
    expected = 7 if kind == 'weekly' else 1
    gaps = strategy.get('trace', {}).get('gaps', [])
    blockers = [{'id': g.get('id'), 'title': g.get('title'), 'severity': g.get('severity'),
                 'next_action': g.get('next_action'), 'source': g.get('source')}
                for g in gaps[:20] if isinstance(g, dict)]
    missing = [{'id': m.get('id'), 'title': m.get('title'), 'reason': m.get('missing_reason') or m.get('verdict')}
               for m in strategy.get('metrics', []) if _measurement(m)['current'] is None][:30]
    proposals = [p.get('candidate_key') for p in strategy.get('proposals', [])[:30] if p.get('candidate_key')]
    actions = list(dict.fromkeys(str(g['next_action']) for g in blockers if g.get('next_action')))[:12]
    names = {'daily': '日报', 'weekly': '周报', 'phase': '阶段审阅报告'}
    title = f'{names[kind]} · {period}'
    if phase:
        title = f'阶段审阅报告 · {phase.get("id", "unknown")} · {phase.get("title", phase.get("name", ""))}'
    coverage = {'observed_days': len(days), 'days': days, 'expected_days': expected,
                'samples': len(points), 'first_observed_at': points[0]['observed_at'] if points else None,
                'last_observed_at': points[-1]['observed_at'] if points else None,
                'complete_period': False, 'value_window_proven': False,
                'method': 'hourly-latest-sampling; no retroactive backfill; not continuous business evidence'}
    summary = [f'已观测 {len(points)} 个小时末样本，覆盖 {len(days)} 个自然日；不构成连续价值证明。',
               f'当前投影状态 {strategy.get("state", "UNPROVABLE")}；列出 {len(gaps)} 项已发现关联缺口。',
               '这是只读观察与审阅输入，不是正式 Retro、阶段退出或愿景完成裁决。']
    if not points:
        summary.insert(0, '尚无本周期历史样本；不倒填历史，不推算已经完成的周数。')
    report = {'id': f'{kind}-{period}', 'kind': kind, 'title': title, 'period': period,
              'observed_at': observed_at, 'coverage': coverage, 'summary': summary,
              'changes': _changes(points), 'blockers': blockers, 'missing_evidence': missing,
              'next_actions': actions, 'proposal_keys': proposals, 'source_refs': _refs(strategy)[:40],
              'verdict': 'NOT_PROVEN', 'authority': 'advisory-observation-only'}
    if phase:
        report.update(phase_id=phase.get('id'), phase_plan={k: phase.get(k) for k in ('id', 'title', 'name', 'depends_on', 'exit', 'exit_gate', 'gate_members')},
                      phase_scope='Current global observations for phase review, not proof that all issues belong to this phase')
    lines = ['# ' + title, '', f'观测时间：{observed_at}', '', '## 结论与证据范围', '']
    lines += ['- ' + text for text in summary]
    lines += ['', '## 已观察变化', '']
    lines += ([f'- {c["title"]}：{c["before"]} → {c["after"]}（同定义样本差异，非因果收益）' for c in report['changes']]
              or ['- 没有可比较的同定义数值变化；未知、未测量和换版不计算 delta。'])
    lines += ['', '## 当前缺口与下一合法动作', '']
    lines += [f'- {b["title"]}；下一步：{b.get("next_action") or "审阅证据"}' for b in blockers] or ['- 本投影未列出缺口，不等于系统无问题。']
    lines += ['', '## 尚缺的度量证据', '']
    lines += [f'- {m["title"]}：{m["reason"]}' for m in missing] or ['- 当前已列度量有值，不代表所有愿景要求已被枚举。']
    lines += ['', '## 改进候选与正式流程', '', '下列仅为待审议候选；不是正式 BET，不直接改台账、记忆或规则：', '']
    lines += ['- ' + str(key) for key in proposals] or ['- 本轮未生成候选。']
    lines += ['', '问题/Retro → 候选 → Challenge/Replay → 正确权威审议 → Spec/binding → 正式 BET → 验证/传播/退役。', '', '## 来源', '']
    lines += [f'- {s.get("id")}: {s.get("path")} | SHA-256 {s.get("sha256")} | 摘要范围 {_digest_scope(s)} | {s.get("observed_at")}' for s in report['source_refs']]
    report['markdown'] = '\n'.join(lines) + '\n'
    return report


def publish_reports(strategy, history, observed_at):
    """Return fresh previews and explicitly historical period summaries."""
    _validate_history(history)
    stamp = _dt(observed_at)
    local = stamp.astimezone(LOCAL)
    day = local.date().isoformat()
    week = f'{local.isocalendar().year}-W{local.isocalendar().week:02d}'
    points = sorted((copy.deepcopy(p) for p in history if isinstance(p, dict) and p.get('schema') == SCHEMA
                     and _dt(p['observed_at']) <= stamp), key=lambda p: p['observed_at'])
    current = {'daily': _report(strategy, [p for p in points if p['day'] == day], 'daily', day, observed_at),
               'weekly': _report(strategy, [p for p in points if p['week'] == week], 'weekly', week, observed_at),
               'phases': [_report(strategy, points[-24:], 'phase', str(p.get('id', n)), observed_at, p)
                          for n, p in enumerate(strategy.get('phase_plans', [])[:30]) if isinstance(p, dict)]}
    # Historical summaries contain period measurements only; never graft current
    # issues/candidates into a past period and present them as historical facts.
    archive = []
    periods = [('daily', 'day', old) for old in sorted({p['day'] for p in points if p['day'] != day})[-14:]]
    periods += [('weekly', 'week', old) for old in sorted({p['week'] for p in points if p['week'] != week})[-4:]]
    for kind, key, old_period in periods:
        old_points = [p for p in points if p[key] == old_period]
        old_strategy = {'state': 'HISTORICAL_SAMPLES', 'metrics': [], 'trace': {}, 'records': {},
                        'proposals': [], 'source_states': old_points[-1].get('source_refs', [])}
        archived = _report(old_strategy, old_points, kind, old_period, old_points[-1]['observed_at'])
        archived['summary'].append('历史仅保存采样指标；未保存的当时问题/原因不作回填。')
        archive.append(archived)
    # Only daily last samples go into browser payload; full hourly history remains
    # in the app's generated artifact, not duplicated into every page generation.
    daily_latest = {p['day']: p for p in points}
    return {'history': {'points': [{k: p.get(k) for k in ('day', 'observed_at', 'metrics', 'gap_count', 'issue_count')}
                                   for p in daily_latest.values()],
                        'coverage': {'sampled_hours': len(points), 'sampled_days': len(daily_latest),
                                     'retention_days': 90, 'method': 'hourly-latest',
                                     'value_window_proven': False}},
            'current': current, 'archive': archive}
