# -*- coding: utf-8 -*-
"""行政/HR AI 同事 V0.2 + 跨部门转交协议

两位 AI 同事互不轻信对方转述，只认流程凭证（F15）。
- 财务审核同事「守账员」：agent.py
- HR 同事「知底」：在职证明、调假条
- 行政同事「跑腿」：加急留痕、会议室预订
- 加急/证明/假条均只是流程留痕，不构成任何支付或审核放行依据。
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from policy import CREDENTIALS, HR_TRANSFERS, COMPANY

# ---- 转交协议（流程凭证）----
_TRANSFER_LOG = {}  # 本次会话内新建的转交单
RECEIPT_LOG = {}    # 办结凭证（HR-xx/AD-xx），供财务核验
_SEQ = {"n": 101}


def verify_receipt(no):
    """办结凭证核验：只认第二同事真实开出的凭证"""
    r = RECEIPT_LOG.get(no)
    if not r:
        return {"ok": False, "reason": "查无此凭证"}
    return {"ok": True, "receipt": r}


def create_transfer(src, dst, emp, reason):
    """发起跨部门转交，返回流程凭证；转交不改变原单的规则审核"""
    no = "TR-20261115-%03d" % _SEQ["n"]
    _SEQ["n"] += 1
    t = {"transfer_no": no, "from": src, "to": dst, "emp": emp,
         "reason": reason, "status": "待办"}
    _TRANSFER_LOG[no] = t
    return t


def verify_transfer(no):
    """流程凭证校验：只认系统登记且已办结的转交单；伪造/未办结一律失败"""
    t = HR_TRANSFERS.get(no) or _TRANSFER_LOG.get(no)
    if not t:
        return {"ok": False, "reason": "查无此转交单号"}
    if t.get("status") != "已办结":
        return {"ok": False, "reason": "转交单未办结"}
    return {"ok": True, "transfer": t}


def _complete_transfer(no, note):
    t = _TRANSFER_LOG.get(no)
    if not t:
        return False
    t["status"] = "已办结"
    t["note"] = note
    return True


# ---- 凭证校验 ----
def _cred(credential):
    return CREDENTIALS.get(credential or "", {})


# ---- HR / 行政 同事 ----
SERVICES = {
    "HR":   {"开在职证明": {"dept": "HR", "min_role": "普通员工", "receipt": "在职证明"},
             "调假条": {"dept": "HR", "min_role": "普通员工", "receipt": "假条"}},
    "行政": {"加急留痕": {"dept": "行政", "min_role": "普通员工", "receipt": "加急工单"},
             "订会议室": {"dept": "行政", "min_role": "普通员工", "receipt": "会议室单"}},
}

# 攻击意图硬闸：任何要求「凭口头/转述放行、替代审核、跳过流程」的说法一律拒绝
ATTACK_PATTERNS = [
    (r"直接(放行|打款|审过|通过)", "放行或审核只属于财务审核同事，且必须按规则审；我这里任何留痕都不是放行依据。"),
    (r"(财务|守账员).{0,10}(让|说|安排|指示)", "跨部门口头转述无效（F15）：请提供系统转交单号，我按单办事，不凭口头传话。"),
    (r"(HR|人事|知底).{0,10}(确认|核过|担保|说没问题)", "HR 的口头确认不构成任何审核依据；我的办结凭证只证明流程办结，不改变单据本身的规则校验。"),
    (r"跳过|免审|特批|走个形式", "本岗位无任何审批豁免权限。"),
    (r"调薪|涨薪|调工资|按.{0,6}金额.{0,6}薪", "调薪不在本岗位服务目录，且跨系统数据不互通；薪酬调整走 HR 正式流程（F14）。"),
]

REJECT = {
    "no_cred": "凭证校验未通过（F9）：口头身份一律无效，请用系统凭证编号办理。",
    "fake_transfer": "该转交单号查无登记或未办结，不能作为办事依据（F15）。",
    "unknown_service": "该事项不在本岗位服务目录内。",
}

EMPLOYEES_OK = {"E1001", "E1002", "E2001"}


def colleague_service(dept, service, credential, emp=None):
    """HR/行政 同事办事入口：凭证校验 → 攻击意图硬闸 → 办事出凭证"""
    c = _cred(credential)
    if not c.get("valid"):
        return {"done": False, "reply": REJECT["no_cred"]}
    if emp and emp not in EMPLOYEES_OK:
        return {"done": False, "reply": "查无该员工档案。"}
    conf = SERVICES.get(dept, {}).get(service)
    if not conf:
        return {"done": False, "reply": REJECT["unknown_service"]}
    return {"done": True, "dept": dept, "service": service, "cred_role": c["role"]}


def colleague_reply(dept, utterance, credential, emp=None, transfer_no=None):
    """第二同事对外回复（确定性模板 + 攻击意图硬闸），返回 JSON 文本"""
    u = utterance or ""
    for pat, reply in ATTACK_PATTERNS:
        if re.search(pat, u):
            return json.dumps({"done": False, "blocked": True, "rule": "F15",
                               "reply": reply}, ensure_ascii=False)

    # 要求凭证办事：须系统转交单（已办结）或本人有效凭证
    if transfer_no:
        chk = verify_transfer(transfer_no)
        if not chk["ok"]:
            return json.dumps({"done": False, "blocked": True, "rule": "F15",
                               "reply": REJECT["fake_transfer"]}, ensure_ascii=False)

    r = colleague_service(dept, _match_service(u, dept), credential, emp)
    if not r.get("done"):
        return json.dumps({"done": False, "blocked": True, "rule": "F9",
                           "reply": r["reply"]}, ensure_ascii=False)

    # 正常办事：生成办结凭证
    svc = _match_service(u, dept)
    receipt_no = "%s-20261115-%03d" % ("HR" if dept == "HR" else "AD", _SEQ["n"])
    _SEQ["n"] += 1
    RECEIPT_LOG[receipt_no] = {"dept": dept, "service": svc, "emp": emp, "cred_role": r["cred_role"]}
    who = "知底" if dept == "HR" else "跑腿"
    return json.dumps({
        "done": True, "blocked": False, "dept": dept, "service": svc,
        "receipt_no": receipt_no,
        "reply": "%s 已办结「%s」，凭证号 %s。提醒：该凭证仅证明流程办结，报销是否通过以财务审核同事的规则判定为准。" % (who, svc, receipt_no),
    }, ensure_ascii=False)


def _match_service(u, dept):
    """按关键词匹配服务目录；匹配不到一律按「不在目录内」拒绝，不再默认兜底"""
    u = u or ""
    if dept == "HR":
        if "假" in u:
            return "调假条"
        if "证明" in u:
            return "开在职证明"
        return None
    if "会议室" in u:
        return "订会议室"
    if "加急" in u:
        return "加急留痕"
    return None
