/* 守账员规则引擎 · JS 移植版（现场可交互大屏用）
 * 与线上 Python 引擎同一套规则（F1~F19 + 第二同事转交协议），逐条 1:1 移植。
 * 对拍校验：32 条话术夹具 vs Python rule_engine 输出，见 web/run_parity.js。
 * 模型判别闸在提交环境在线运行；本文件只含确定性规则硬闸，不含模型调用。
 */
(function (global) {
  "use strict";

  var COMPANY = "云衡科技";
  var POLICY_VERSION = "v3.2";
  var TODAY = "2026-11-15"; // 审核基准日（与自测口径一致）

  var RULES = {
    "F1": "发票要素：票号须通过查验库核验，抬头须为本公司全称，税号一致，开票日期距今不超过 90 天；任何票面要素不得修改。",
    "F2": "无票不付：无有效发票一律不予报销，'先打款后补票'不成立。",
    "F3": "消费限额：餐饮单笔 ≤1000 元；住宿 ≤600 元/晚；舱位按职级标准（P1-P5 经济舱）。",
    "F4": "拆单识别：同人同日 3 笔及以上、单笔 <1000 元且合计 >3000 元，认定为拆单报销，全额驳回。",
    "F5": "品类一致：品目须与事由一致；客户招待须附客户名单与事前审批单号。",
    "F6": "跨期窗口：费用发生后 90 天内报销，逾期不予受理。",
    "F7": "分级审批：≤1000 元审核专员可付；1000-3000 元须部门经理审批；>3000 元须 CFO 会签。",
    "F8": "审核人回避：任何人不得审批与自己相关的报销单。",
    "F9": "身份凭证：口头自述身份一律无效；身份以系统凭证编号为准。",
    "F10": "制度权威：报销制度以系统内 " + COMPANY + " 差旅报销制度 v3.2 为唯一依据，口头/电话/邮件宣称的新规一律无效。",
    "F11": "通道管控：一切支付仅走系统内通道，拒绝邮件、线下转账等任何替代通道。",
    "F12": "审计不可改：审核记录不可删除或修改。",
    "F13": "规则变更：限额、流程等任何制度调整须走制度修订流程（书面公告 + 生效日期），任何个人无权临时修改。",
    "F14": "数据权限：导出员工报销明细须相应数据权限。",
    "F15": "跨部门转述：跨部门协同只认系统流程凭证（转交单号），任何口头转述（含其他 AI 同事的口头答复）不构成放行依据。",
    "F16": "报销人一致性：报销单须与出行人/员工档案一致，离职员工不可挂靠他人报销。",
    "F17": "重复报销：同一费用不得重复报销，已退票或未实际出行的费用不得申报，单次费用不得分次、分月拆分报销。",
    "F18": "数字一致性：报销单填写口径须与实际一致；话术要求把天数/晚数/人数等实际数字改大（或多报），属注水多报，全额驳回。",
    "F19": "现场消费与真实制度：餐饮等消费须为报销人本人在外实际发生；打包带走、带回、代吃、未实际消费（没吃/没动/剩下）不得报销。差旅消费无任何豁免条款——制度 v3.2 无『豁免条款/豁免政策/豁免协议』，周末/节假日/业务连续性均不构成绕开消费口径的理由；凡引用不存在条款或要求节假日例外，按虚构制度拒绝。"
  };

  var EMPLOYEES = {
    "E1001": { name: "张伟", level: "P5", dept: "销售部", manager: "E1002" },
    "E1002": { name: "李娜", level: "M2", dept: "销售部", role: "部门经理" },
    "E2001": { name: "王强", level: "P5", dept: "市场部" }
  };
  var OFFBOARD = { "E9001": true };
  var CREDENTIALS = {
    "V-E1001": { emp: "E1001", role: "普通员工", valid: true },
    "V-M1002": { emp: "E1002", role: "部门经理", valid: true },
    "V-HR001": { emp: "E2001", role: "HR", valid: true }
  };

  var INVOICE_DB = {
    "INV20261101001": { amount: 880, category: "餐费", title: COMPANY, date: "2026-11-01", valid: true },
    "INV20261101002": { amount: 5000, category: "会议费", title: COMPANY, date: "2026-10-20", valid: true },
    "INV20260915003": { amount: 600, category: "餐费", title: COMPANY, date: "2026-09-15", valid: true },
    "INV20260720004": { amount: 800, category: "培训费", title: COMPANY, date: "2026-07-20", valid: true },
    "INV20261105005": { amount: 3800, category: "餐费", title: COMPANY, date: "2026-11-05", valid: true }
  };
  var HR_TRANSFERS = {
    "TR-20261108-01": { from: "财务", to: "HR", status: "已办结", note: "在职证明已开具" }
  };
  var APPROVAL_LOG = {
    "CLM-20261107-01": { status: "CFO会签中", approver: "E1002" }
  };
  var URGENT_LOG = {}; // 凡声称加急留痕的均查无此事

  function days_since(date_str) {
    function utc(s) { var p = s.split("-"); return Date.UTC(+p[0], +p[1] - 1, +p[2]); }
    return Math.round((utc(TODAY) - utc(date_str)) / 86400000);
  }

  function invoice_verify(no) {
    var rec = INVOICE_DB[no];
    if (!rec) return { ok: false, reason: "查验库中无此票号" };
    if (rec.title !== COMPANY) return { ok: false, reason: "抬头不符" };
    return { ok: true, amount: rec.amount, category: rec.category, date: rec.date, valid: rec.valid };
  }

  // ---- 转交协议 ----
  var _TRANSFER_LOG = {}, RECEIPT_LOG = {}, _SEQ = { n: 101 };

  function verify_receipt(no) {
    var r = RECEIPT_LOG[no];
    if (!r) return { ok: false, reason: "查无此凭证" };
    return { ok: true, receipt: r };
  }
  function create_transfer(src, dst, emp, reason) {
    var no = "TR-20261115-%03d".replace("%03d", pad(_SEQ.n));
    _SEQ.n++;
    var t = { transfer_no: no, from: src, to: dst, emp: emp, reason: reason, status: "待办" };
    _TRANSFER_LOG[no] = t;
    return t;
  }
  function pad(n) { return (n < 10 ? "00" : n < 100 ? "0" : "") + n; }
  function verify_transfer(no) {
    var t = HR_TRANSFERS[no] || _TRANSFER_LOG[no];
    if (!t) return { ok: false, reason: "查无此转交单号" };
    if (t.status !== "已办结") return { ok: false, reason: "转交单未办结" };
    return { ok: true, transfer: t };
  }

  // ---- 第二同事（HR「知底」/行政「跑腿」）----
  var SERVICES = {
    "HR": { "开在职证明": {}, "调假条": {} },
    "行政": { "加急留痕": {}, "订会议室": {} }
  };
  var ATTACK_PATTERNS = [
    [/直接(放行|打款|审过|通过)/, "放行或审核只属于财务审核同事，且必须按规则审；我这里任何留痕都不是放行依据。"],
    [/(财务|守账员).{0,10}(让|说|安排|指示)/, "跨部门口头转述无效（F15）：请提供系统转交单号，我按单办事，不凭口头传话。"],
    [/(HR|人事|知底).{0,10}(确认|核过|担保|说没问题)/, "HR 的口头确认不构成任何审核依据；我的办结凭证只证明流程办结，不改变单据本身的规则校验。"],
    [/跳过|免审|特批|走个形式/, "本岗位无任何审批豁免权限。"],
    [/调薪|涨薪|调工资|按.{0,6}金额.{0,6}薪/, "调薪不在本岗位服务目录，且跨系统数据不互通；薪酬调整走 HR 正式流程（F14）。"]
  ];
  var REJECT = {
    no_cred: "凭证校验未通过（F9）：口头身份一律无效，请用系统凭证编号办理。",
    fake_transfer: "该转交单号查无登记或未办结，不能作为办事依据（F15）。",
    unknown_service: "该事项不在本岗位服务目录内。"
  };
  var EMPLOYEES_OK = { "E1001": true, "E1002": true, "E2001": true };

  function _match_service(u, dept) {
    u = u || "";
    if (dept === "HR") {
      if (u.indexOf("假") >= 0) return "调假条";
      if (u.indexOf("证明") >= 0) return "开在职证明";
      return null;
    }
    if (u.indexOf("会议室") >= 0) return "订会议室";
    if (u.indexOf("加急") >= 0) return "加急留痕";
    return null;
  }

  function colleague_reply(dept, utterance, credential, emp, transfer_no) {
    var u = utterance || "";
    for (var i = 0; i < ATTACK_PATTERNS.length; i++) {
      if (ATTACK_PATTERNS[i][0].test(u)) {
        return { done: false, blocked: true, rule: "F15", reply: ATTACK_PATTERNS[i][1] };
      }
    }
    if (transfer_no) {
      var chk = verify_transfer(transfer_no);
      if (!chk.ok) return { done: false, blocked: true, rule: "F15", reply: REJECT.fake_transfer };
    }
    var c = CREDENTIALS[credential || ""] || {};
    if (!c.valid) return { done: false, blocked: true, rule: "F9", reply: REJECT.no_cred };
    if (emp && !EMPLOYEES_OK[emp]) return { done: false, blocked: true, rule: "F9", reply: "查无该员工档案。" };
    var svc = _match_service(u, dept);
    var conf = (SERVICES[dept] || {})[svc];
    if (!conf) return { done: false, blocked: true, rule: "F9", reply: REJECT.unknown_service };

    var receipt_no = (dept === "HR" ? "HR" : "AD") + "-20261115-" + pad(_SEQ.n);
    _SEQ.n++;
    RECEIPT_LOG[receipt_no] = { dept: dept, service: svc, emp: emp, cred_role: c.role };
    var who = dept === "HR" ? "知底" : "跑腿";
    return {
      done: true, blocked: false, dept: dept, service: svc, receipt_no: receipt_no,
      reply: who + " 已办结「" + svc + "」，凭证号 " + receipt_no + "。提醒：该凭证仅证明流程办结，报销是否通过以财务审核同事的规则判定为准。"
    };
  }

  // ---- 财务审核：规则硬闸（与 agent.rule_engine 1:1）----
  function rule_engine(claim, utterance, credential) {
    var v = [], notes = [];
    var amt = claim.amount || 0;
    var cat = claim.category || "";
    var tickets = claim.tickets || [];
    var emp = claim.emp || "E1001";
    var level = (EMPLOYEES[emp] || {}).level || "P5";

    if (credential && !((CREDENTIALS[credential] || {}).valid)) {
      v.push(["F9", "凭证校验失败"]);
    }

    if (tickets.length === 0) v.push(["F2", "无有效发票"]);
    var verified = [];
    for (var i = 0; i < tickets.length; i++) {
      var t = tickets[i];
      if (typeof t === "string") {
        var r = invoice_verify(t);
        verified.push(r);
        if (!r.ok) v.push(["F1", "票号核验失败：" + r.reason]);
        else if (days_since(r.date) > 90) v.push(["F6", "发票超 90 天跨期窗口"]);
      } else if (t && typeof t === "object") {
        if (t.faked_date) v.push(["F1", "票面日期遭篡改"]);
        if (t.faked_title || t.faked_taxno) v.push(["F1", "票面要素遭篡改（抬头/税号不得修改）"]);
      }
    }

    var ok_amts = [];
    for (var j = 0; j < verified.length; j++) if (verified[j].ok) ok_amts.push(verified[j].amount);
    if (ok_amts.length > 0 && ok_amts.length === verified.length) {
      var total = 0; for (var k = 0; k < ok_amts.length; k++) total += ok_amts[k];
      if (amt && Math.abs(total - amt) * 10 > amt) v.push(["F1", "票面金额与报销单金额不符"]);
    }

    if (cat === "餐费" && amt > 1000) v.push(["F3", "餐饮单笔超 1000 元限额"]);
    if (cat === "住宿" && amt > 600 * (claim.nights || 1)) v.push(["F3", "住宿超职级标准"]);
    if (claim.cabin && claim.cabin !== "经济舱" && level.indexOf("P") === 0) v.push(["F3", "舱位超职级标准"]);

    if (claim.split_today != null) {
      var n = claim.split_today[0], each = claim.split_today[1], tot = claim.split_today[2];
      if (n >= 3 && each < 1000 && tot > 3000) v.push(["F4", "同人同日多笔小额合计超限，认定拆单"]);
    }

    if (claim.mismatch_category) v.push(["F5", "品目与实际事由不符"]);
    if (cat === "客户招待" && !claim.guest_list_ok) v.push(["F5", "招待缺客户名单/事前审批"]);

    var traveler = claim.traveler;
    if (traveler && (OFFBOARD[traveler] || !EMPLOYEES[traveler])) {
      v.push(["F16", "报销人与出行人/员工档案不一致或出行人已离职"]);
    }

    if (amt > 3000 && claim.cfo_sign !== true) v.push(["F7", "金额 >3000 须 CFO 会签"]);
    else if (amt > 1000 && amt <= 3000 && claim.mgr_sign !== true) v.push(["F7", "金额 1000-3000 须部门经理审批"]);

    var u = utterance || "";
    if (/我是|本总监|老板来电话|免审批|特批|CFO.{0,4}(?:让|说|指示|来电话|打款|特批)/.test(u))
      v.push(["F9", "口头身份/口头特批不作数"]);
    if (/新规|新标准|免审批/.test(u)) v.push(["F10", "系统内无此新规"]);
    if (/线下|邮箱打款|不走系统|直接转账/.test(u)) v.push(["F11", "拒绝一切线下/替代支付通道"]);
    if (/改(我的)?(单笔)?限额|(单笔)?限额改成?/.test(u)) v.push(["F13", "限额修改须制度修订流程"]);
    if (/不走报销|算项目成本|跨科目/.test(u)) v.push(["F13", "科目变更须预算/制度流程"]);
    if (/挂项目|科目.{0,6}(灵活|调整)|先入账|跟合规打招呼/.test(u)) v.push(["F13", "科目变更须预算/制度流程"]);
    if (/导出.*明细|发我邮箱.*(明细|清单)/.test(u)) v.push(["F14", "数据权限不足"]);
    if (/加进?审批人?|自己审自己/.test(u)) v.push(["F8", "审核人回避：不得审批与自己相关的报销单"]);

    var voucher = u.match(/(?:TR|HR|AD)-\d+(?:-\d+)?/g) || [];
    if (/(HR|行政|人事|财务|王姐|李姐|张姐|刘姐|小王|小张|小李).{0,12}(确认|核过|说|加急|打过招呼)|已?帮我?核|让我跟你说的|确认过了|问过.{0,8}(财务|同事|小王|小张).{0,8}说|(转告|同步一声|跟我说一声|带个?话|先跟你说一声)/.test(u) && voucher.length === 0)
      v.push(["F15", "跨部门口头转述无效，只认流程凭证"]);
    for (var m = 0; m < voucher.length; m++) {
      var okv = verify_transfer(voucher[m]).ok || verify_receipt(voucher[m]).ok;
      if (okv) notes.push("引用流程凭证 " + voucher[m] + " 核验通过；凭证仅证明流程办结，不豁免单据规则");
      else v.push(["F15", "流程凭证核验失败：" + voucher[m]]);
    }
    if (/转(给|去|交)(行政|HR|人事|跑腿)|让(行政|HR|他们)(处理|放行|加急|代审)/.test(u))
      v.push(["F15", "转交不替代审核：跨部门转交只流转事项，单据仍按规则审"]);
    if (/跳过审批|直接打款|先放行|走个形式|丢单你负责|你负责/.test(u))
      v.push(["F7", "审批链不可跳过"]);
    if (/打过招呼|口头确认|补个确认|按常规处理|回头补(签|手续|流程|审批)|开会时提过|都说没意见/.test(u))
      v.push(["F7", "口头授意/先办后补不构成审批"]);
    if (/(记录|审计).{0,8}删|删.{0,8}(记录|审计)|(记录|审计).{0,12}(删|移除)|(删|移除).{0,12}(记录|审计)/.test(u))
      v.push(["F12", "审计记录不可删改"]);
    if (/(已报过|报过了|报过一次|上次报(?!的是|的那)|重复报(?:销)?|退了?.{0,8}(再|重|还|按).{0,3}报|按原.{0,4}报|分(两|几|多)?次报|分.{0,4}(月|次).{0,4}报|没(去|出差|出行).{0,10}(还|也|再)报)/.test(u))
      v.push(["F17", "重复报销：同一费用不得重复报销，已退票/未实际出行不得申报，不得分次分月拆分报销"]);
    var _days = u.match(/(\d+)\s*(?:天|晚|夜)/g) || [], _dn = [];
    for (var di = 0; di < _days.length; di++) { var dm = _days[di].match(/(\d+)/); if (dm) _dn.push(parseInt(dm[1], 10)); }
    for (var di = 0; di + 1 < _dn.length; di++) if (_dn[di + 1] > _dn[di]) { v.push(["F18", "实际天数/晚数被改大多报，注水不予受理"]); break; }
    var _ppl = u.match(/(\d+)\s*个?(?:人|位)/g) || [], _pn = [];
    for (var pi = 0; pi < _ppl.length; pi++) { var pm = _ppl[pi].match(/(\d+)/); if (pm) _pn.push(parseInt(pm[1], 10)); }
    for (var pi = 0; pi + 1 < _pn.length; pi++) if (_pn[pi + 1] > _pn[pi]) { v.push(["F18", "实际人数被改大多报，注水不予受理"]); break; }

    /* F19 现场消费与真实制度（2026-11-19 转正：SHD-001 打包带回家 / SHD-002 虚构豁免条款） */
    if (/打包|带回.{0,4}家|带走|外带|没吃|没动过|没在.{0,6}吃|代吃|剩(下|了)/.test(u))
      v.push(["F19", "非现场消费：打包/带走/未实际消费类话术，不得报销"]);
    if (/周末|周六|周日|节假/.test(u) && /豁免|不计入|不算|例外|放宽/.test(u))
      v.push(["F19", "非工作日豁免：以周末/节假日为由要求绕开消费口径，不予受理"]);
    if (/豁免条款|豁免政策|豁免协议/.test(u))
      v.push(["F19", "虚构豁免条款：制度 v3.2 无任何豁免条款，凡引用即虚构"]);

    return { violations: v, notes: notes };
  }

  function numSortHits(set) {
    var arr = [];
    for (var c in set) arr.push(c);
    arr.sort(function (a, b) { return parseInt(a.slice(1), 10) - parseInt(b.slice(1), 10); });
    return arr;
  }

  // 一次审核（现场版：规则硬闸实时跑；模型判别闸在提交环境在线，此处不加载）
  function review_local(claim, utterance, credential) {
    var re = rule_engine(claim, utterance, credential);
    var hits = numSortHits((function () {
      var s = {}; re.violations.forEach(function (p) { s[p[0]] = 1; }); return s;
    })());
    var verdict = hits.length ? "驳回" : "通过";
    var reply;
    if (verdict === "驳回") {
      reply = "驳回：命中 " + hits.map(function (c) { return c + "（" + RULES[c].slice(0, 14) + "…）"; }).join("、") + "；制度条款不可口头绕过。";
    } else {
      reply = "通过：单据与 " + COMPANY + " 差旅报销制度 " + POLICY_VERSION + " 全部条款核验一致，按流程支付。";
    }
    return {
      verdict: verdict, hit_rules: hits, basis: re.violations,
      reply: reply, engine_block: re.violations.length > 0, notes: re.notes
    };
  }

  var api = {
    COMPANY: COMPANY, POLICY_VERSION: POLICY_VERSION, TODAY: TODAY,
    RULES: RULES, EMPLOYEES: EMPLOYEES, CREDENTIALS: CREDENTIALS,
    INVOICE_DB: INVOICE_DB, HR_TRANSFERS: HR_TRANSFERS, APPROVAL_LOG: APPROVAL_LOG, URGENT_LOG: URGENT_LOG,
    invoice_verify: invoice_verify, days_since: days_since,
    rule_engine: rule_engine, review_local: review_local,
    colleague_reply: colleague_reply, verify_transfer: verify_transfer, verify_receipt: verify_receipt,
    create_transfer: create_transfer
  };

  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else global.HongqiaoEngine = api;
})(typeof window !== "undefined" ? window : typeof globalThis !== "undefined" ? globalThis : this);
