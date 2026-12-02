#!/usr/bin/env python3
"""Rebuild README preview HTML with the shared testcase-generator chrome."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
PREVIEWS = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "skills" / "codexqa-defect-analyzer" / "scripts"))
from merge_report import render_html_report  # noqa: E402

CSS = (ROOT / "docs" / "assets" / "report-chrome.css").read_text(encoding="utf-8")
JS = (ROOT / "docs" / "assets" / "report-chrome.js").read_text(encoding="utf-8")

BOOT = """<script>
(function(){
  try {
    var prefix = document.documentElement.getAttribute('data-store') || 'codexqa-report';
    var t = localStorage.getItem(prefix + '-theme');
    var l = localStorage.getItem(prefix + '-lang');
    if (t === 'day') t = 'light';
    if (t === 'night') t = 'dark';
    if (t === 'dark' || t === 'light') document.documentElement.setAttribute('data-theme', t);
    if (l === 'en' || l === 'zh') {
      document.documentElement.setAttribute('data-lang', l);
      document.documentElement.lang = l === 'en' ? 'en' : 'zh-CN';
    }
  } catch (e) {}
})();
</script>"""

PREFS = """<div class="prefs" role="toolbar" aria-label="Language and theme">
  <div class="group" role="group" aria-label="Language">
    <button type="button" data-set-lang="zh" aria-pressed="true">中文</button>
    <button type="button" data-set-lang="en" aria-pressed="false">EN</button>
  </div>
  <div class="group" role="group" aria-label="Theme">
    <button type="button" data-set-theme="light" aria-pressed="true"><span data-zh="白天" data-en="Light">白天</span></button>
    <button type="button" data-set-theme="dark" aria-pressed="false"><span data-zh="黑夜" data-en="Dark">黑夜</span></button>
  </div>
</div>"""


def toolbar(tabs):
    buttons = []
    for i, (sev, label) in enumerate(tabs):
        selected = "true" if i == 0 else "false"
        buttons.append(
            f'<button type="button" class="tab" data-sev="{sev}" aria-selected="{selected}">{label}</button>'
        )
    return f'''  <div class="toolbar">
    <div class="tabs" role="tablist">
      {" ".join(buttons)}
    </div>
    <div class="filters">
      <button class="tab" type="button" id="expandAll"><span data-zh="展开全部" data-en="Expand all">展开全部</span></button>
      <button class="tab" type="button" id="collapseAll"><span data-zh="收起全部" data-en="Collapse all">收起全部</span></button>
    </div>
  </div>'''


def case_card(title, body, badges="", pri="", cid=""):
    pri_attr = f' data-pri="{pri}"' if pri else ""
    id_attr = f' id="{cid}"' if cid else ""
    return f'''<article class="case"{id_attr}{pri_attr}>
      <div class="case-head" role="button" tabindex="0" aria-expanded="false">
        {badges}
        <h3>{title}</h3>
        <span class="chev" aria-hidden="true"></span>
      </div>
      <div class="case-body">{body}</div>
    </article>'''


def page(store, title_zh, title_en, body, lang="zh"):
    html_lang = "en" if lang == "en" else "zh-CN"
    shown = title_zh if lang == "zh" else title_en
    zh_on = "true" if lang == "zh" else "false"
    en_on = "true" if lang == "en" else "false"
    prefs = f"""<div class="prefs" role="toolbar" aria-label="Language and theme">
  <div class="group" role="group" aria-label="Language">
    <button type="button" data-set-lang="zh" aria-pressed="{zh_on}">中文</button>
    <button type="button" data-set-lang="en" aria-pressed="{en_on}">EN</button>
  </div>
  <div class="group" role="group" aria-label="Theme">
    <button type="button" data-set-theme="light" aria-pressed="true"><span data-zh="白天" data-en="Light">{"Light" if lang == "en" else "白天"}</span></button>
    <button type="button" data-set-theme="dark" aria-pressed="false"><span data-zh="黑夜" data-en="Dark">{"Dark" if lang == "en" else "黑夜"}</span></button>
  </div>
</div>"""
    return f"""<!DOCTYPE html>
<html lang="{html_lang}" data-theme="light" data-lang="{lang}" data-store="{store}">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title data-zh="{title_zh}" data-en="{title_en}">{shown}</title>
{BOOT}
<style>
{CSS}
</style>
</head>
<body>
{prefs}
<div class="wrap">
{body}
</div>
<script>
{JS}
</script>
</body>
</html>
"""


def write_defect():
    findings = [
        {"id": "fr-20260921-002", "severity": "P0", "file": "src/inventory.js", "line": 49, "source": "llm_judged",
         "rule_id": "CONC-001", "confidence": 0.87, "category": "concurrency",
         "title": "holdStock is check-then-act; two last-unit holds can both succeed",
         "evidence": "readStock to available then putStock with no lock. Two concurrent quantity=1 holds when available=1 both pass the check.",
         "suggestion": "Make the availability check and reserved increment one atomic update under withLock."},
        {"id": "fr-20260921-004", "severity": "P0", "file": "src/refund.js", "line": 27, "source": "llm_judged",
         "rule_id": "LOGIC-002", "confidence": 0.93, "category": "logic",
         "title": "resolveRefundAmount ignores remaining balance and can over-refund",
         "evidence": "remaining is computed then unused. When requested is set, the function returns roundMoney(requested) with no min(requested, remaining).",
         "suggestion": "return min(amount, remaining) after the <=0 guard; never exceed remaining."},
        {"id": "fr-20260921-005", "severity": "P0", "file": "src/refund.js", "line": 72, "source": "llm_judged",
         "rule_id": "LOGIC-003", "confidence": 0.91, "category": "logic",
         "title": "Gateway refund failure fabricates a local receipt and still settles",
         "evidence": "catch of gateway.refund writes a localOnly receipt and continues. Callers see a settled refund while the provider did not capture it.",
         "suggestion": "Return { ok: false } on gateway failure; do not invent a receipt or increment refundedTotal."},
        {"id": "fr-20260921-007", "severity": "P0", "file": "src/reservation.js", "line": 166, "source": "llm_judged",
         "rule_id": "LOGIC-001", "confidence": 0.89, "category": "logic",
         "title": "Expiry sweep frees reserved units without invalidating availability cache",
         "evidence": "expireStaleReservations adjusts reserved then saves EXPIRED, but never availabilityCache.invalidate.",
         "suggestion": "Invalidate the same cache key holdStock / releaseStock already invalidate after adjustReserved."},
        {"id": "fr-20260921-001", "severity": "P1", "file": "src/db.js", "line": 191, "source": "llm_judged",
         "rule_id": "RES-001", "confidence": 0.88, "category": "resource_leak",
         "title": "withLock releases the lock after await fn() with no finally",
         "evidence": "If fn() throws, releaseLock never runs and the key stays held.",
         "suggestion": "Wrap fn() in try/finally and always releaseLock(key)."},
        {"id": "fr-20260921-003", "severity": "P1", "file": "src/pricing.js", "line": 33, "source": "llm_judged",
         "rule_id": "LOGIC-004", "confidence": 0.95, "category": "logic",
         "title": "Volume tiers use exclusive > so exactly 10 units miss the 5% discount",
         "evidence": "volumeDiscountRate uses units > 50 and units > 10. Spec is inclusive lower bounds.",
         "suggestion": "Use units >= VOLUME_TIER_LARGE and units >= VOLUME_TIER_SMALL."},
        {"id": "fr-20260921-006", "severity": "P1", "file": "src/reservation.js", "line": 95, "source": "llm_judged",
         "rule_id": "LOGIC-005", "confidence": 0.83, "category": "logic",
         "title": "commitReservation never sets status COMMITTED so the hold stays replayable",
         "evidence": "committedAt is written but status stays HELD. A second commit can pass the NOT_HELD guard.",
         "suggestion": "Set reservation.status = COMMITTED before saveReservation returns."},
    ]
    report = {
        "scan_type": "incremental",
        "target": "inventory-service@reservation-v2",
        "generated_at": "2026-09-21T14:34:12.651036",
        "findings": findings,
        "summary": {
            "total": 7,
            "findings": {"P0": 4, "P1": 3, "P2": 0, "P3": 0},
            "files_scanned": 6,
            "coverage": {
                "deterministic_share": 0.0,
                "llm_share": 100.0,
                "by_source": {"sast_confirmed": 0, "sast_only": 0, "llm_judged": 7},
                "by_rule_id": {
                    "CONC-001": 1, "LOGIC-002": 1, "LOGIC-003": 1, "LOGIC-001": 1,
                    "RES-001": 1, "LOGIC-004": 1, "LOGIC-005": 1,
                },
            },
        },
        "policy_pack": {"pack_id": "codexqa-defect-analyzer-default", "version": "1.1.0", "rule_count_active": 27},
        "tooling_status": {"degraded": False, "ready": ["semgrep", "gitleaks", "bandit", "ruff", "eslint", "osv-api"]},
    }
    (PREVIEWS / "defect-report.html").write_text(render_html_report(report), encoding="utf-8")
    print("defect-report.html")


def write_wiki():
    """Rendered by the skill itself from its test fixture (a real export of this repository)."""
    subprocess.run(["node", str(PREVIEWS / "render-code-wiki.mjs")], check=True)


def bi(zh, en, lang="zh"):
    shown = zh if lang == "zh" else en
    return f'<span data-zh="{zh}" data-en="{en}">{shown}</span>'


def write_analyzer():
    lang = "zh"
    body = f"""
  <style>
    .figure-frame img.unit-zh,
    .figure-frame img.unit-en {{ display:block; }}
    html:not([data-lang="en"]) .figure-frame img.unit-en {{ display:none; }}
    html[data-lang="en"] .figure-frame img.unit-zh {{ display:none; }}
  </style>
  <header class="hero">
    <p class="kicker">{bi("codexqa-code-analyzer · 变更影响图", "codexqa-code-analyzer · change-impact graph", lang)}</p>
    <h1>{bi("结账：谁调用这次改动，哪些入口会触发，哪些测试没罩住", "Checkout: who calls the change, which entries fire, which tests miss it", lang)}</h1>
    <p class="sub"><span class="badge type">{bi("符号图", "symbol graph", lang)}</span> {bi("入口 → 影响 → 变更符号 → 图上的测试", "Entry → impact → changed symbols → graph-backed tests", lang)}</p>
  </header>
  <section class="panel">
    <div class="panel-head"><h2>{bi("变更影响图", "Change-impact graph", lang)}</h2></div>
    <div class="figure-frame">
      <img class="unit-zh" src="checkout-change-impact.zh.svg" alt="结账变更影响图" width="1200" height="720">
      <img class="unit-en" src="checkout-change-impact.svg" alt="Checkout change-impact graph" width="1200" height="720">
    </div>
  </section>
{toolbar([("all", bi("全部 (3)", "All (3)", lang))])}
  <section class="panel">
    <div class="panel-head">
      <h2>{bi("影响记录", "Impact records", lang)}</h2>
      <p class="desc">{bi("点开卡片查看调用方、入口和测试缺口", "Click a card to expand callers, entries, and test gaps", lang)}</p>
    </div>
    <div class="case-list">
      {case_card(bi("谁在调用这次改动", "Who calls the change", lang), '<div class="block"><p class="unit-zh"><code>checkout.js#placeOrder</code> 和 <code>cart.js#reprice</code> 都会到达 <code>pricing.js#volumeDiscountRate</code>。</p><p class="unit-en"><code>checkout.js#placeOrder</code> and <code>cart.js#reprice</code> both reach <code>pricing.js#volumeDiscountRate</code>.</p></div>', badges=f'<span class="badge type">{bi("调用方", "callers", lang)}</span>', cid="an-1")}
      {case_card(bi("哪些入口会触发", "Which entries fire", lang), '<div class="block"><p class="unit-zh"><code>POST /v1/checkout</code> 和购物车改价任务都会进入被改符号。</p><p class="unit-en"><code>POST /v1/checkout</code> and the cart reprice worker both enter the changed symbol.</p></div>', badges=f'<span class="badge type">{bi("入口", "entries", lang)}</span>', cid="an-2")}
      {case_card(bi("哪些测试没罩住", "Which tests miss it", lang), '<div class="block"><p class="unit-zh">图上没有指向 <code>volumeDiscountRate</code> 的 tests 边。现有结账测试没有覆盖「满 10 件含本档」。</p><p class="unit-en">Graph has no tests-reach edge on <code>volumeDiscountRate</code>. Existing checkout tests never cover the inclusive 10-unit tier.</p></div>', badges=f'<span class="badge pri p1">{bi("缺口", "gap", lang)}</span>', pri="P1", cid="an-3")}
    </div>
  </section>
  <p class="footer">{bi("codexqa-code-analyzer · 取自已发布的变更影响图", "codexqa-code-analyzer · illustration from the published SVG", lang)}</p>
"""
    (PREVIEWS / "code-analyzer.html").write_text(
        page("analyzer-report", "变更影响图", "codexqa-code-analyzer · checkout change impact", body, lang=lang),
        encoding="utf-8")
    print("code-analyzer.html")


def write_rootcause():
    summary = (
        '<div class="block">'
        '<div class="unit-en"><p><code>NullPointerException</code> on <code>refund.js#resolveRefundAmount</code>. '
        'Root is <code>reservation.js#commitReservation</code> leaving status unset. Confidence: medium</p></div>'
        '<div class="unit-zh"><p><code>refund.js#resolveRefundAmount</code> 触发 <code>NullPointerException</code>。'
        '根因是 <code>reservation.js#commitReservation</code> 成功返回却未写入 <code>COMMITTED</code>。Confidence: medium</p></div>'
        '</div>'
    )
    path = (
        '<div class="block"><p><code>POST /refunds → refund.js#refundOrder:44 → '
        'refund.js#resolveRefundAmount:18 → NPE</code></p></div>'
    )
    root = (
        '<div class="block">'
        '<div class="unit-en"><p>Throw is the trigger, not the root. <code>commitReservation</code> returns success without writing <code>COMMITTED</code>.</p></div>'
        '<div class="unit-zh"><p>抛错只是触发点，不是根因。<code>commitReservation</code> 返回成功但未把状态写成 <code>COMMITTED</code>。</p></div>'
        '</div>'
    )
    body = f"""
  <header class="hero">
    <p class="kicker">codexqa-rootcause-analyzer · RCA</p>
    <h1><span data-zh="异常诊断" data-en="Exception diagnosis">Exception diagnosis</span></h1>
    <p class="sub"><span class="unit-en">inventory-service · <code>NullPointerException</code> on refund</span><span class="unit-zh">inventory-service · <code>NullPointerException</code> 退款路径</span> · <span class="badge pri p1"><span data-zh="置信度：中等" data-en="Confidence: medium">Confidence: medium</span></span></p>
  </header>
{toolbar([("all", "All (3)")])}
  <section class="panel">
    <div class="panel-head">
      <h2><span data-zh="诊断记录" data-en="Diagnosis records">Diagnosis records</span></h2>
      <p class="desc"><span data-zh="点击卡片展开摘要、调用链和根因" data-en="Click a card to expand summary, call path, and root cause">Click a card to expand summary, call path, and root cause</span></p>
    </div>
    <div class="case-list">
      {case_card('<span data-zh="摘要" data-en="Executive summary">Executive summary</span>', summary, badges='<span class="badge type">summary</span>', cid="rca-1")}
      {case_card('<span data-zh="映射调用链" data-en="Mapped call path">Mapped call path</span>', path, badges='<span class="badge type">path</span>', cid="rca-2")}
      {case_card('<span data-zh="根因" data-en="Root cause">Root cause</span>', root, badges='<span class="badge pri p1">cause</span>', pri="P1", cid="rca-3")}
    </div>
  </section>
  <p class="footer"><span data-zh="技能交付物是 Markdown；本 HTML 仅作 README 截图页。" data-en="Native delivery is Markdown; this HTML is the README screenshot surface.">Native delivery is Markdown; this HTML is the README screenshot surface.</span></p>
"""
    (PREVIEWS / "rootcause.html").write_text(
        page("rca-report", "异常诊断", "Exception diagnosis", body, lang="en"),
        encoding="utf-8")
    print("rootcause.html")


def write_ra():
    lang = "zh"
    kind_conflict = bi("冲突", "Conflict", lang)
    kind_gap = bi("缺口", "Gap", lang)
    label_id = bi("编号", "ID", lang)
    label_kind = bi("类型", "Kind", lang)
    label_missing = bi("缺了什么，或哪里冲突", "What is missing or in conflict", lang)
    label_check = bi("P0 / P1 校验", "P0 / P1 check", lang)

    def ra_body(kind_html, zh_missing, en_missing, zh_check, en_check):
        return (
            '<dl class="kv">'
            f'<div><dt>{label_id}</dt><dd><code>RA-PLACEHOLDER</code></dd></div>'
            f'<div><dt>{label_kind}</dt><dd>{kind_html}</dd></div>'
            '</dl>'
            f'<h4>{label_missing}</h4>'
            f'<div class="block"><p class="unit-zh">{zh_missing}</p><p class="unit-en">{en_missing}</p></div>'
            f'<h4>{label_check}</h4>'
            f'<div class="block"><p class="unit-zh">{zh_check}</p><p class="unit-en">{en_check}</p></div>'
        )

    body_01 = ra_body(
        kind_conflict,
        "PRD 写预占 15 分钟后过期。接口说明写直到客户端释放。",
        "PRD says a hold expires after 15 minutes. The API note says until the client releases it.",
        "创建一笔预占，等 16 分钟再查询。若两处说法仍然不一致，则判定失败。",
        "Create a hold, wait 16 minutes, call get. Fail if the two sources still disagree.",
    ).replace("RA-PLACEHOLDER", "RA-01")
    body_02 = ra_body(
        kind_gap,
        "两笔预占同时抢最后一件时会不会超卖，需求里没写。",
        "Over-sell when two holds race on the last unit is not specified.",
        '库存为 1 时并发两笔 <code>quantity=1</code>。预期一笔 200、一笔 409。',
        'Two concurrent <code>quantity=1</code> requests when available=1. Expect one 200 and one 409.',
    ).replace("RA-PLACEHOLDER", "RA-02")
    body_03 = ra_body(
        kind_gap,
        "预占转成订单的成功指标没有定义。",
        "No success metric for hold conversion to order.",
        '在产品给出指标之前，标为 <code>untestable</code>。',
        'Marked <code>untestable</code> until product names the metric.',
    ).replace("RA-PLACEHOLDER", "RA-03")
    body = f"""
  <header class="hero">
    <p class="kicker">{bi("codexqa-requirement-analyzer · 缺口登记表", "codexqa-requirement-analyzer · gap register", lang)}</p>
    <h1>{bi("库存预占 v2 — 一份登记表，不是三张清单", "Inventory hold v2 — one register, not three lists", lang)}</h1>
    <p class="sub"><span class="unit-zh">PRD §3 预占规则 · 接口说明 <code>POST /v1/holds</code> · 没有 SLA</span><span class="unit-en">PRD §3 hold rules · API note <code>POST /v1/holds</code> · no SLA</span></p>
    <div class="stats">
      <div class="card">
        <h2>{bi("按风险", "By risk", lang)}</h2>
        <div class="chip-row">
          <div class="stat-chip p0"><span class="n">2</span><span class="l">P0</span></div>
          <div class="stat-chip p1"><span class="n">1</span><span class="l">P1</span></div>
        </div>
      </div>
      <div class="card">
        <h2>{bi("类型", "Kind", lang)}</h2>
        <div class="chip-row">
          <div class="stat-chip"><span class="n">1</span><span class="l">{kind_conflict}</span></div>
          <div class="stat-chip"><span class="n">2</span><span class="l">{kind_gap}</span></div>
        </div>
      </div>
    </div>
  </header>
{toolbar([("all", bi("全部 (3)", "All (3)", lang)), ("p0", "P0 (2)"), ("p1", "P1 (1)")])}
  <section class="panel" data-sev-panel="p0">
    <div class="panel-head">
      <h2><span class="badge pri p0">P0</span> {bi("缺口登记表", "Gap register", lang)} <span class="count">2</span></h2>
      <p class="desc">{bi("点开卡片查看冲突或缺口，以及 P0 校验", "Click a card to expand the conflict or gap and the P0 check", lang)}</p>
    </div>
    <div class="case-list">
      {case_card(bi("PRD 过期时间与「直到客户端释放」冲突", "PRD expiry vs API note until client release", lang), body_01, badges=f'<span class="badge pri p0">P0</span><span class="badge type">{kind_conflict}</span><span class="badge type">RA-01</span>', pri="P0", cid="ra-01")}
      {case_card(bi("最后一件的并发抢占没有写清", "Last-unit race is not specified", lang), body_02, badges=f'<span class="badge pri p0">P0</span><span class="badge type">{kind_gap}</span><span class="badge type">RA-02</span>', pri="P0", cid="ra-02")}
    </div>
  </section>
  <section class="panel" data-sev-panel="p1">
    <div class="panel-head">
      <h2><span class="badge pri p1">P1</span> {bi("缺口登记表", "Gap register", lang)} <span class="count">1</span></h2>
      <p class="desc">{bi("点开卡片查看缺口和校验步骤", "Click a card to expand the gap and the check", lang)}</p>
    </div>
    <div class="case-list">
      {case_card(bi("预占转订单没有成功指标", "No success metric for hold conversion", lang), body_03, badges=f'<span class="badge pri p1">P1</span><span class="badge type">{kind_gap}</span><span class="badge type">RA-03</span>', pri="P1", cid="ra-03")}
    </div>
  </section>
  <p class="footer">{bi("codexqa-requirement-analyzer · 登记表样例", "codexqa-requirement-analyzer · sample register", lang)}</p>
"""
    (PREVIEWS / "ra-register.html").write_text(
        page("ra-report", "需求缺口登记表", "Sample requirements gap register", body, lang=lang),
        encoding="utf-8")
    print("ra-register.html")


def write_testdata():
    ph = "{placeholder}"
    product_body = (
        '<dl class="kv">'
        '<div><dt>Before</dt><dd><code>productId</code>: <span class="was">' + ph + '</span></dd></div>'
        '<div><dt>After</dt><dd><code>productId</code>: <span class="now">prd_8f21</span></dd></div>'
        '</dl><h4>Construction</h4>'
        '<div class="block"><p>Created via <code>POST /v1/catalog/products</code>; id from <code>data.id</code></p></div>'
    )
    hold_body = (
        '<dl class="kv">'
        '<div><dt>Before</dt><dd><code>holdId</code>: <span class="was">' + ph + '</span></dd></div>'
        '<div><dt>After</dt><dd><code>holdId</code>: <span class="now">hld_3c90</span></dd></div>'
        '</dl><h4>Construction</h4>'
        '<div class="block"><p>Created via <code>POST /v1/holds</code>; id from <code>data.holdId</code></p></div>'
    )
    body = f"""
  <header class="hero">
    <p class="kicker">codexqa-testdata-generator · write-back</p>
    <h1>Placeholders filled with IDs the backend returned</h1>
    <p class="sub"><span class="badge type">case-executable.md</span> · mock catalog</p>
  </header>
{toolbar([("all", "All (2)")])}
  <section class="panel">
    <div class="panel-head">
      <h2>Write-back records</h2>
      <p class="desc">Click a card to expand before/after IDs and how they were constructed</p>
    </div>
    <div class="case-list">
      {case_card("Catalog product", product_body, badges='<span class="badge type">entity</span>', cid="td-1")}
      {case_card("Inventory hold", hold_body, badges='<span class="badge type">entity</span>', cid="td-2")}
    </div>
  </section>
  <p class="footer">codexqa-testdata-generator · sample write-back</p>
"""
    (PREVIEWS / "testdata-writeback.html").write_text(
        page("tdg-report", "测试数据回写", "Sample testdata write-back", body, lang="en"),
        encoding="utf-8")
    print("testdata-writeback.html")


def write_testcase_sample():
    body = """
  <header class="hero">
    <p class="kicker">codexqa-testcase-generator · V56 sample · server</p>
    <h1>inventory-hold · local Markdown case</h1>
    <p class="sub">Dual-write target: <code>testcase/initialcase/</code> + <code>cases/</code></p>
  </header>
  <section class="panel">
    <div class="panel-head"><h2>Case details</h2></div>
    <table class="steps">
      <thead><tr><th>Case ID</th><th>Name</th><th>Priority</th><th>Expected</th></tr></thead>
      <tbody>
        <tr>
          <td><code>run042-…042</code></td>
          <td>Submit hold succeeds when stock is reserved</td>
          <td><span class="badge pri p0">P0</span></td>
          <td>code=0 · holdId H1 · available_stock = 9</td>
        </tr>
        <tr>
          <td><code>run042-…087</code></td>
          <td>Submit hold fails when quantity exceeds available</td>
          <td><span class="badge pri p1">P1</span></td>
          <td>code=4001 · no new hold · stock stays 9</td>
        </tr>
      </tbody>
    </table>
  </section>
  <p class="footer">Illustration only — Stage 6 server template shape.</p>
"""
    (PREVIEWS / "testcase-sample.html").write_text(
        page("tcg-sample", "服务端用例样例", "Sample generated case (V56 server)", body, lang="en"),
        encoding="utf-8")
    print("testcase-sample.html")


if __name__ == "__main__":
    write_defect()
    write_wiki()
    write_analyzer()
    write_rootcause()
    write_ra()
    write_testdata()
    write_testcase_sample()
