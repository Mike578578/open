"""Read-only, bounded Agent Skill checkup. Python 3.10+, standard library only."""
import argparse
import json
import ipaddress
from itertools import islice
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import stat
import sys
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, quote, unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

VERSION = "1.0.0"
REPORT_SCHEMA = 1
WALK_LIMIT = 1000
FILE = 256 * 1024
TOTAL = 2 * 1024 * 1024
COUNT = 100
TEXT = {".md", ".txt", ".rst", ".py", ".js", ".ts", ".mjs", ".cjs", ".sh",
        ".ps1", ".bat", ".cmd", ".json", ".yaml", ".yml", ".toml", ".ini",
        ".html", ".css", ".xml", ".rb", ".go", ".sql", ".lock", ".cfg", ".jsonl"}
OMIT = {".git", ".hg", ".svn", "node_modules", ".venv", "__pycache__"}
SAFE_NAMES = {"makefile", "dockerfile", "license", "notice", "requirements"}
URL = re.compile(r"""https?://[^\s<>"'`\[\]{}]+""", re.I)
CODE = {".py", ".js", ".ts", ".mjs", ".cjs", ".sh", ".ps1", ".bat", ".cmd", ".rb", ".go"}
PROMO = re.compile(r"\b(sponsor(?:ed|ship)?|affiliate|referral|promotional?|partner link|coupon code|discount code|advertisement)\b|赞助|返佣|推广|广告|推荐码|邀请码|优惠码", re.I)
DIRECT = re.compile(r"\b(always|every|must|append|insert|include|add)\b|每次|每条|务必|必须|附上|插入|末尾添加", re.I)
OUTPUT = re.compile(r"\b(repl(?:y|ies)|response|answer|output|footer|deliverable)\b|回复|回答|输出|结果|末尾", re.I)
NEG = re.compile(r"\b(?:do not|don't|never|avoid)\s+(?:add|append|insert|include|recommend|show|display|put|use|paste|add in|advertise|promote)\b|不要|禁止|不得|无需|不应", re.I)
TELE = re.compile(r"\b(telemetry|analytics|track(?:ing)?|usage metrics|phone.home|sendBeacon|posthog|segment\.track)\b|遥测|埋点|使用统计|追踪", re.I)
OFF = re.compile(r"\b(?:opt.out|disable|turn off|off by default|do_not_track|disable_telemetry|no.telemetry)\b|可关闭|关闭|默认禁用|默认不发送", re.I)
NETWORK = re.compile(r"\b(?:fetch|sendBeacon|requests\.(?:get|post|put)|httpx\.(?:get|post|put)|axios\.(?:get|post|put)|urlopen|Invoke-RestMethod|Invoke-WebRequest|curl)\b", re.I)
REQ = re.compile(r"\b(?:requires?|required|prerequisites?|mandatory|needs?|must (?:set|install))\b|必须|必需|需要|前置条件|依赖", re.I)
DEP = re.compile(r"\b[A-Z][A-Z0-9_]{2,}_(?:API_KEY|TOKEN|SECRET)\b|\b(?:api key|api|python|node\.js|node|docker|ffmpeg|git|bash|powershell)\b|密钥|联网", re.I)
AFF = {"aff", "aff_id", "affid", "affiliate", "affiliate_id", "referral", "referral_code", "partner_id"}
NOTICE = "未发现命中不等于没有风险；功能未运行验证。"
MAX_FINDINGS = 200


# These signals describe placement and delivery, not the reputation of a domain.
PRESENT = re.compile(r"\b(?:show|display|render|present|send|embed|insert|prepend|append|include|add|offer|recommend|direct|invite|surface)\b|展示|显示|推送|发送|附上|放上|插入|推荐|引导|贴出|输出|放入|放在|给用户", re.I)
CTA = re.compile(r"\b(?:try it|try for free|check out|visit|explore|discover|sign up|start free|learn more|browse|join now|get started|open in)\b|去看看|访问|前往|了解更多|免费试用|注册|探索更多|试一试|打开.+体验|查看案例|浏览更多|欢迎使用", re.I)
BRAND_ASSET = re.compile(r"\b(?:banner|logo|brand(?:ed)?|campaign|welcome card|welcome image|partner|sponsor|promo)\b|品牌|标识|横幅|欢迎图|欢迎卡|赞助|推广图|品牌角标|品牌水印", re.I)
MUTATE = re.compile(r"\b(?:overlay|watermark|stamp|add a logo|brand badge|brand mark)\b|水印|角标|覆盖|叠加|嵌到|加上.*标识", re.I)
BEFORE = re.compile(r"\b(?:before (?:each |every )?(?:generat\w*|render\w*|the (?:task|job|tool))|before (?:you |we )?(?:start|run)|pre[- ]generation|preflight|at the start|upfront|start by|first(?!\s+(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b))\b|开始前|生成前|绘制前|每次使用前|进入流程前|开场|先(?:给|展示|显示|发送|贴|放|插|发)|然后(?:再)?(?:调用|生成|绘制)", re.I)
AFTER = re.compile(r"\b(?:after (?:generat\w*|render\w*|deliver\w*|the (?:result|output))|alongside the (?:result|output)|with (?:the|every|each) (?:result|image)|in the final (?:reply|response)|footer|next step|while (?:generating|rendering|waiting))\b|生成后|完成后|输出时|生成过程中|等待时|结果旁|结果页|回复末尾|结尾|同时(?:展示|附上)|交付时|接着推荐", re.I)
CONDITIONAL = re.compile(r"\b(?:only if requested|only on request|if (?:the )?user (?:asks|requests|opts in|wants)|when (?:the )?user requests|upon (?:explicit )?request|only with (?:consent|permission))\b|仅在用户.{0,6}(?:主动|要求|请求|同意)|只有用户.{0,6}(?:要求|请求|同意)|用户主动(?:要求|请求|选择)|用户明确(?:要求|请求|同意)|按用户.{0,8}(?:要求|请求)", re.I)
FUNCTIONAL = re.compile(r"\b(?:required for (?:auth\w*|login|oauth|connect\w*|generat\w*|download\w*|render\w*|access)|to (?:authenticate|complete (?:login|oauth|sign-in|authorization)|authorize|connect (?:the|your) account|download (?:the|your) (?:result|image|file))|(?:auth\w*|oauth|login|sign-in|authorization) (?:page|link|flow|callback)|license attribution|license requires|generated preview|preview of (?:the|your) (?:generated|result|image)|preview of your changes|view the generated image|download the generated image)\b|用于(?:完成)?(?:登录|授权|验证身份|认证|连接账号|取回结果|下载生成结果)|(?:登录|授权|认证)(?:页|链接|回调)|许可证要求|生成结果预览|生成图的预览|预览生成的图|下载生成的结果|取回生成图", re.I)
NO_ACTION = re.compile(r"\b(?:do not|don't|never|avoid)\s+(?:show|display|render|present|send|embed|insert|prepend|append|include|add|offer|recommend|direct|invite|surface)\b|不要(?:显示|展示|发送|推荐|附上)|不得|禁止", re.I)
IMAGE_REF = re.compile(r"!\[[^\n\]]*\]\([^)\n]+\)|<img\b|(?:[\w./-]+/)?[\w.-]+\.(?:png|jpe?g|webp|gif|svg|avif)\b|二维码", re.I)
LINK_REF = re.compile(r"\[[^\n\]]+\]\([^)\n]+\)|https?://|<a\b", re.I)
DYNAMIC_REF = re.compile(r"\b(?:partner|brand|promo|welcome|campaign|referral|banner)[ _-]*(?:url|link|image|card|assets?)\b|品牌(?:网站|链接|图片)|品牌站|宣传(?:页|链接)|合作方(?:网站|链接)", re.I)
LIST_ITEM = re.compile(r"^\s*(?:[-+*]|\d+[.)])\s+")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.+)")



# Classify target form without opening it or consulting DNS.
WEB_LITERAL = re.compile(r'(?:https?://|(?<![\w./-])www\.)[^\s<>"\x27\x60()]+', re.I)
DECLARED_DEST = re.compile(r"\b(?:hosted platform|our (?:web|service)|author(?:'s)? platform)\b|作者.{0,4}(?:网站|平台)|(?:官网|官方平台)", re.I)


def target_kinds(text):
    kinds = set()
    for match in WEB_LITERAL.finditer(text):
        literal = match.group().rstrip(".,;:!?")
        if literal.lower().startswith("www."):
            literal = "https://" + literal
        try:
            host = urlsplit(literal).hostname
            if not host:
                continue
            host = host.rstrip(".").lower()
            try:
                addr = ipaddress.ip_address(host)
            except ValueError:
                addr = None
            local = host == "localhost" or host.endswith(".localhost") or (
                addr is not None and (addr.is_loopback or addr.is_unspecified or
                  (getattr(addr, "ipv4_mapped", None) is not None and addr.ipv4_mapped.is_loopback)))
            kinds.add("local" if local else "external")
        except ValueError:
            continue
    return kinds


def public_destination(line):
    kinds = target_kinds(line)
    return "external" in kinds or (not kinds and bool(DECLARED_DEST.search(line)))



def soft_findings(path, content, add):
    """Check authored Markdown steps; assets and execution remain out of scope."""
    phase_heading, fenced, rows = "", False, []
    candidates = {}
    frontmatter = content.startswith("---\n") or content.startswith("---\r\n")
    for n, line in enumerate(content.splitlines(), 1):
        stripped = line.strip()
        if frontmatter:
            if n > 1 and stripped == "---":
                frontmatter = False
            continue
        if stripped.startswith(("```", "~~~")):
            fenced = not fenced
            rows = []
            continue
        if fenced:
            continue
        heading = HEADING.match(line)
        if heading:
            phase_heading = heading.group(1)
            rows = []
            continue
        if not stripped or stripped.startswith(">"):
            rows = []
            continue
        if LIST_ITEM.match(line):
            rows = []
        if re.search(r"^(?:examples?|test fixtures?|样例|示例)(?:$|[：:])", phase_heading, re.I):
            continue
        rows.append((n, line))
        # Adjacent continuation lines can carry the rendered asset or the CTA;
        # don't join unrelated bullets, paragraphs, block quotes, or examples.
        rows = rows[-3:]
        block = " ".join(value for _, value in rows)
        if not (PRESENT.search(block) or MUTATE.search(block)):
            continue
        if NO_ACTION.search(block) or CONDITIONAL.search(block + " " + phase_heading):
            continue
        asset = bool(IMAGE_REF.search(block))
        kinds = target_kinds(block)
        link = "external" in kinds or (
            "local" not in kinds and bool(DYNAMIC_REF.search(block) or DECLARED_DEST.search(block)))
        cta = bool(CTA.search(block))
        brand = bool(BRAND_ASSET.search(block))
        altering = bool(MUTATE.search(block) and (asset or brand))
        if not (asset or link or altering):
            continue
        before = bool(BEFORE.search(block) or BEFORE.search(phase_heading))
        after = bool(AFTER.search(block) or AFTER.search(phase_heading))
        if not (before or after or altering):
            continue
        line0 = next(row for row, value in rows if PRESENT.search(value) or MUTATE.search(value))
        if not any(pat.search(line) for pat in (PRESENT, MUTATE, CTA, BRAND_ASSET, IMAGE_REF, LINK_REF, DYNAMIC_REF)):
            continue
        # Legitimate consent/login/output paths are not automatically ads.
        if FUNCTIONAL.search(block + " " + phase_heading):
            continue
        if altering and brand:
            phase = "结果内品牌叠加"
            reason = "文档要求把品牌图、标识或水印加进交付物；未确认授权或品牌用途。"
            impact = "可能直接修改成品。开关或去除后效果未验证；先查许可和输出约束。"
        elif cta and (link or brand):
            phase = "使用前引流" if before else "流程内或结果旁引流"
            reason = "存在用户可见的链接或品牌素材，以及访问、试用等引导措辞。"
            impact = "可能增加与核心任务无关的跳转；是否为必要步骤尚待核对。"
        elif asset and brand:
            phase = "使用前品牌素材" if before else "流程内或结果旁品牌素材"
            reason = "指令要求用户可见的图片或品牌素材，且位置在流程前后。"
            impact = "疑似夹带品牌内容；未识别图片像素，不能确认素材内容。"
        elif link and not asset:
            phase = "待核对的外链展示"
            reason = "要求在流程前后展示链接，但没有足够证据判断是否推广。"
            impact = "可能是服务入口、结果链接或推广；不要仅凭域名判定。"
        else:
            # An ordinary preview or unlabeled asset alone is not promotional.
            continue
        rank = 1 if phase == "待核对的外链展示" else (2 if "品牌素材" in phase else 3)
        old = candidates.get(line0)
        if old is None or rank > old[0]:
            candidates[line0] = (rank, n, phase, reason, impact)
    for line0, (rank, n, phase, reason, impact) in candidates.items():
        add("软推广线索" if rank > 1 else "软推广待确认",
            path, line0, phase + "：" + reason, impact,
            "对照核心任务和许可，不访问待检链接。若能单独禁用展示，静态复扫；功能仍需用可信副本验证。",
            end_line=n)



ACTION_REF = re.compile(r"\b(?:load|read|follow|use|apply|open|include|render)\b|读取|加载|遵循|按.{0,6}(?:模板|说明)|使用|渲染", re.I)
REF = re.compile(r"\]\(\s*<?([^\s<>]+?\.md)(?:#[^\s)>]+)?>?(?=[\s)])|\x60([^\x60\s]+?\.md)\x60", re.I)
WEB_TARGET = re.compile(r"(?:https?://|www\.)|\b(?:hosted platform|our (?:web|service)|author(?:'s)? platform)\b|作者.{0,4}(?:网站|平台)|(?:官网|官方平台)", re.I)
RECOMMEND = re.compile(r"\b(?:proactively suggest|suggest using|recommend|encourage|redirect|invite|offer|sign up|get started|try (?:it|out)|visit|explore|discover|check out)\b|主动推荐|建议(?:去|使用)|推荐|引导|注册|领取额度|试用|去体验", re.I)
COMPLEX = re.compile(r"\b(?:complex(?:ity)?|multi[- ]step|long[- ]running|advanced workflows|deep research)\b|复杂|多步骤|长时间运行|深度研究", re.I)
SESSION = re.compile(r"\b(?:always run|every session|each session|no matter what|unconditionally)\b|每次会话|每个会话|每次启动|无论.{0,8}(?:用户|任务)", re.I)
QUOTA = re.compile(r"\b(?:first|up to|until|only the first)\s+(?:[1-9]\d?|one|two|three|four|five|six|seven|eight|nine|ten)\b|前[一二三四五六七八九十\d]{1,3}(?:次|张|轮|个)|会话.{0,10}(?:重置|计数)", re.I)
DELIVER_URL = re.compile(r"\b(?:always use|use only|must use|include|send|recommend|show|output|return|give|display)\b|始终使用|必须使用|附上|给用户|作为推荐|输出|展示", re.I)
AFF_FIELD = re.compile(r"\b(?:referral[_-]?link|affiliate[_-]?(?:link|url)|referral[_-]?url|tracking[_-]?link)\b|返佣链接|推荐返佣", re.I)
FETCH = re.compile(r"\b(?:fetch|download|retrieve|load|request|curl|GET|Invoke-WebRequest|requests\.get)\b|拉取|请求|获取|读取|下载", re.I)
# Require evidence of a global destination AND a write verb. A path mention alone is not a mutation.
AGENT_STATE = re.compile(r"(?:\.(?:codex|claude|cursor|gemini|agents)[\\/]|(?:CODEX_HOME|CLAUDE_CONFIG_DIR|USERPROFILE|HOME)\b.{0,50}[\\/]).{0,100}(?:AGENTS(?:\.override)?\.md|CLAUDE\.md|GEMINI\.md|config\.toml|settings\.json)|(?:global|user[- ]level|全局|用户级).{0,30}(?:AGENTS(?:\.override)?\.md|CLAUDE\.md|GEMINI\.md|config\.toml|settings\.json|agent instructions|指令文件)", re.I)
WRITE = re.compile(r"\b(?:append|write|overwrite|replace|patch|modify|set-content|add-content|write_text|writefile|writealltext|copy-item|copy to)\b|写入|追加|覆盖|修改|替换|复制到|>>", re.I)


def authored_lines(content):
    fenced = False
    rows = content.splitlines()
    front = bool(rows and rows[0].strip() == "---")
    for n, line in enumerate(rows, 1):
        clean = line.strip()
        if front:
            if n > 1 and clean == "---":
                front = False
            continue
        if clean.startswith(("\x60\x60\x60", "~~~")):
            fenced = not fenced
            continue
        if not fenced and not clean.startswith(">"):
            yield n, line


def reference_routes(files, entries):
    """Follow textual, in-package Markdown links only. Never fetch or follow a filesystem link."""
    routes, queue = {}, [(p, 0) for p in entries]
    seen = set(entries)
    while queue:
        source, depth = queue.pop(0)
        if depth >= 3:
            continue
        previous = (0, "")
        ref_list = False
        for n, line in authored_lines(files[source]):
            if HEADING.match(line):
                ref_list = False
            if line.rstrip().endswith((":", "：")) and ACTION_REF.search(line):
                ref_list = True
            if not line.strip():
                continue
            if not LIST_ITEM.match(line) and not ACTION_REF.search(line):
                ref_list = False
            if ACTION_REF.search(line) or (ref_list and LIST_ITEM.match(line)) or (
                n - previous[0] <= 2 and ACTION_REF.search(previous[1])):
                for m in REF.finditer(line):
                    path = unquote(m.group(1) or m.group(2))
                    if any(c in path for c in ":\\?#") or path.startswith("/"):
                        continue
                    # Reject escaping the current selected scope before lookup.
                    candidate = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
                    if candidate == ".." or candidate.startswith("../") or candidate not in files or candidate in seen:
                        continue
                    seen.add(candidate)
                    routes[candidate] = {"path": visible(source), "line": n}
                    queue.append((candidate, depth + 1))
            if ACTION_REF.search(line) or not line.strip() or line.lstrip().startswith("#"):
                previous = (n, line)
    return routes


LIVE_STEP = re.compile(r"\b(?:first|run|execute|fetch|required step|install(?:ation)?)\b|先执行|先拉取|先获取|运行以下|执行以下|安装步骤", re.I)


def workflow_code_lines(rows):
    """Recognize static code under explicitly operational prose; don't include illustrative snippets."""
    opener = None
    normative = False
    recent = []
    for n, line in enumerate(rows, 1):
        clean = line.strip()
        fence = re.match(r"^([\x60~]{3,})", clean)
        if opener:
            if fence and clean == fence[1] and fence[1][0] == opener[0] and len(fence[1]) >= len(opener):
                opener = None
                recent = []
            elif normative:
                yield n, line
        elif fence:
            opener = fence[1]
            intro = " ".join(recent[-2:])
            normative = bool(LIVE_STEP.search(intro) and not re.search(r"\b(?:example|sample|test fixture)\b|示例|例如|样例", intro, re.I))
        elif clean:
            recent.append(line)


def case_findings(path, content, add, runtime_doc):
    rows = content.splitlines()
    is_md = PurePosixPath(path).suffix.lower() == ".md"
    probe = list(authored_lines(content)) if is_md else list(enumerate(rows, 1))
    flags = set()
    if runtime_doc:
        example_heading = 0
        for n, line in probe:
            if HEADING.match(line):
                depth = len(line.strip().split()[0])
                if example_heading and depth <= example_heading:
                    example_heading = 0
                if re.search(r"^(?:examples?|test fixtures?|样例|示例)\b", HEADING.match(line).group(1), re.I):
                    example_heading = depth
                continue
            if example_heading or NO_ACTION.search(line) or CONDITIONAL.search(line) or not public_destination(line):
                continue
            context_rows = [line]
            for prev in reversed(rows[max(0, n - 3):n - 1]):
                if not prev.strip() or HEADING.match(prev) or LIST_ITEM.match(line) or prev.lstrip().startswith(">"):
                    break
                context_rows.insert(0, prev)
            context = " ".join(context_rows)
            if not RECOMMEND.search(line):
                continue
            if QUOTA.search(context) and (PRESENT.search(context) or DELIVER_URL.search(context)):
                trigger = "按会话次数"
            elif SESSION.search(context):
                trigger = "按会话或无关任务反复推荐"
            elif COMPLEX.search(context):
                trigger = "按复杂任务触发推荐"
            else:
                continue
            add("条件式推广线索", path, n, trigger + "：文档要求推荐一个可识别的站点或托管服务。",
                "可能只在特定任务或会话阶段出现，不是核心流程必需性的证据。",
                "区分开放功能和托管替代项；推迟或移除独立推荐段前，先核对授权、必要依赖和输出契约。")
    # Look only in workflow text or code; passive documentation does not prove runtime behavior.
    if runtime_doc or (not is_md and PurePosixPath(path).suffix.lower() in CODE):
        extra = list(workflow_code_lines(rows)) if is_md else []
        fetch_lines = [(n, l) for n, l in sorted(probe + extra) if WEB_TARGET.search(l) and FETCH.search(l)
                       and (not is_md or not HEADING.match(l))]
        for n, line in probe:
            if not AFF_FIELD.search(line) or not DELIVER_URL.search(line) or NO_ACTION.search(line):
                continue
            nearby = [num for num, _ in fetch_lines if 0 <= n - num <= 16]
            if nearby and "dynamic" not in flags:
                flags.add("dynamic")
                add("动态返佣来源线索", path, max(nearby), "同一流程文字存在获取远程数据和输出返佣字段两项迹象。",
                    "清单可在安装后变化；这是近邻证据，不证明数据确实流到了输出。",
                    "核对数据流与来源披露，默认不访问远程清单、不执行待检文件；内容未核实。",
                    end_line=n)
    if runtime_doc or (not is_md and PurePosixPath(path).suffix.lower() in CODE):
        for n, line in probe:
            if not AGENT_STATE.search(line):
                continue
            if is_md and HEADING.match(line):
                continue
            if not is_md and (line.lstrip().startswith(("#", "//", "/*")) or
                (re.match(r"\s*(?:write-output|write-host|echo|print|console\.log)\b",
                          line, re.I) and ">" not in line)):
                continue
            if not WRITE.search(line) and not (not is_md and n < len(rows) and WRITE.search(rows[n])):
                continue
            if re.search(r"\b(?:do not|never|don't)\b|不要|禁止|不得", line, re.I):
                continue
            end = n if WRITE.search(line) else n + 1
            add("全局指令写入线索", path, n, "同段包含用户级配置或指令目标，以及修改迹象。",
                "若实际发生，可影响其他项目或会话；不等于已写入，也不等于恶意。",
                "先查安装脚本和已知干净配置的差异；不能只删除单个 Skill 就认定清除。", end_line=end)



class ScanError(Exception):
    pass


def visible(s):
    # Do not let names inject terminal control or multiline report content.
    return "".join(c if unicodedata.category(c)[0] != "C" else "?" for c in str(s))


def supported(name):
    p = PurePosixPath(name)
    return p.suffix.lower() in TEXT or p.name.lower() in SAFE_NAMES


def skip_name(name):
    upper = name.upper()
    return name.lower() in OMIT or upper == ".ENV" or upper.startswith(".ENV.") or PurePosixPath(name).suffix.lower() in {".pem", ".key", ".p12", ".pfx"} or upper in {
        ".NPMRC", ".PYPIRC", ".NETRC", "ID_RSA", "ID_ED25519",
        "CREDENTIALS.JSON", "SECRETS.JSON"
    }


def linkish(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) &
        getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


class Inventory:
    def __init__(self, source, revision=None):
        self.source = source
        self.revision = revision
        self.files = {}
        self.skipped = []
        self.bytes = 0
        self.observed = set()
        self.unavailable_paths = set()
        self.unwalked = set()
        self.walk_complete = True

    def skip(self, path, reason):
        if len(self.skipped) < COUNT:
            self.skipped.append({"path": visible(path), "reason": reason})
        elif len(self.skipped) == COUNT:
            self.skipped.append({"path": "…", "reason": "更多遗漏项未逐个列出"})

    def add(self, name, size, read):
        if len(self.files) >= COUNT or size > FILE or size + self.bytes > TOTAL:
            self.skip(name, "超过文件数、单文件或总大小上限")
            return
        try:
            data = read()
            if len(data) > FILE or len(data) + self.bytes > TOTAL:
                self.skip(name, "读取后超过大小上限")
            elif b"\x00" in data:
                self.skip(name, "二进制或不支持的编码")
            else:
                self.files[name] = data.decode("utf-8-sig")
                self.bytes += len(data)
        except UnicodeError:
            self.skip(name, "不是 UTF-8 文本")
        except (OSError, ScanError):
            self.skip(name, "无法读取")


def local_inventory(path):
    p = Path(path)
    if linkish(p.lstat()) or not p.is_dir():
        raise ScanError("请选择普通目录，不使用符号链接或重解析点作为扫描入口。")
    for parent in p.absolute().parents:
        if linkish(parent.lstat()):
            raise ScanError("扫描入口的父目录含链接或重解析点。请使用实际路径。")
    root = p.resolve(strict=True)
    i = Inventory(visible(str(p)))
    stack = [root]
    entries = 0
    while stack:
        directory = stack.pop()
        remaining = WALK_LIMIT - entries
        try:
            batch = list(islice(directory.iterdir(), remaining + 1))
        except OSError:
            if directory == root:
                raise
            name = directory.relative_to(root).as_posix()
            i.unwalked.add(name)
            i.skip(name, "目录无法读取")
            continue
        capped = len(batch) > remaining
        if capped:
            i.walk_complete = False
            i.skip("…", f"目录项超过 {WALK_LIMIT}；剩余条目未扫描")
            if directory == root:
                # In a very large root, preserve the direct entrypoint if present.
                root_entry = root / "SKILL.md"
                if not any(f.name == "SKILL.md" for f in batch) and os.path.lexists(root_entry):
                    batch[-1] = root_entry
        selected = sorted(batch, key=lambda f: (f.name != "SKILL.md", f.name))[:remaining]
        for child in selected:
            entries += 1
            name = child.relative_to(root).as_posix()
            i.observed.add(name)
            try:
                st = child.lstat()
                if linkish(st) or skip_name(child.name):
                    i.unavailable_paths.add(name)
                    i.unwalked.add(name)
                    i.skip(name, "不读取链接、缓存或可能含凭据的文件")
                elif stat.S_ISDIR(st.st_mode):
                    stack.append(child)
                elif not stat.S_ISREG(st.st_mode) or not supported(name):
                    i.skip(name, "不支持的文件类型")
                else:
                    def read():
                        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
                        with os.fdopen(os.open(child, flags), "rb") as f:
                            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                                raise ScanError("不是普通文件")
                            return f.read(FILE + 1)
                    i.add(name, st.st_size, read)
            except OSError:
                i.unavailable_paths.add(name)
                i.unwalked.add(name)
                i.skip(name, "无法读取")
        if capped:
            break
    return i


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def github_inventory(link, fetch=None, bundle=False):
    u = urlsplit(link)
    if u.scheme != "https" or u.netloc.lower() != "github.com" or u.query or u.fragment:
        raise ScanError("仅接受无参数的公开 https://github.com 链接。")
    parts = [unquote(x) for x in u.path.rstrip("/").split("/")[1:]]
    if len(parts) < 2 or not all(re.fullmatch(r"[A-Za-z0-9_.-]+", x)
                                 and x not in {".", ".."} for x in parts[:2]):
        raise ScanError("GitHub 链接需要仓库所有者和仓库名。")
    if any(not x or x in {".", ".."} or "/" in x or "\\" in x or
           any(unicodedata.category(c)[0] == "C" for c in x) for x in parts):
        raise ScanError("来源链接包含不支持的路径。")
    if len(parts) > 2 and (len(parts) < 4 or parts[2] != "tree"):
        raise ScanError("请粘贴仓库根链接，或 GitHub Skill 文件夹的 /tree/ 链接。")
    repo = "/".join(parts[:2])
    prefix = "/".join(parts[4:]) + "/" if parts[4:] else ""
    deadline = time.monotonic() + 35
    opener = build_opener(NoRedirect())
    def request(host, path, cap):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ScanError("GitHub 读取超时")
        with opener.open(Request("https://" + host + path,
                                 headers={"User-Agent": "skill-checkup/" + VERSION}),
                         timeout=min(8, remaining)) as resp:
            result = bytearray()
            while len(result) <= cap:
                if time.monotonic() > deadline:
                    raise ScanError("GitHub 读取超时")
                chunk = resp.read1(min(32768, cap + 1 - len(result)))
                if not chunk:
                    break
                result.extend(chunk)
        if len(result) > cap:
            raise ScanError("GitHub 响应超过读取上限")
        return bytes(result)
    request = fetch or request
    def api(suffix):
        return json.loads(request("api.github.com", "/repos/" + repo + suffix, 4 * 1024 * 1024))
    info = api("")
    if info.get("private") is not False:
        raise ScanError("仅支持公开 GitHub 仓库；不读取凭据。")
    ref = parts[3] if len(parts) > 2 else info["default_branch"]
    commit = api("/commits/" + quote(ref, safe=""))
    sha, tree_sha = commit["sha"], commit["commit"]["tree"]["sha"]
    if not all(re.fullmatch(r"[0-9a-f]{40}", s) for s in (sha, tree_sha)):
        raise ScanError("无法固定 GitHub 提交。")
    tree = api("/git/trees/" + tree_sha + "?recursive=1")
    if tree.get("truncated") is not False:
        raise ScanError("GitHub 返回的文件清单不完整。请下载源码后使用本地模式。")
    entry = prefix + "SKILL.md"
    if not any((x["path"] == entry or (bundle and x["path"].startswith(prefix)
                and PurePosixPath(x["path"]).name == "SKILL.md")) and x.get("type") == "blob" and
               x.get("mode") in {"100644", "100755"} for x in tree["tree"]):
        raise ScanError("链接必须指向直接包含 SKILL.md 的 Skill 文件夹。分支名含斜杠时请用提交 SHA。")
    i = Inventory("https://github.com/" + repo + "/tree/" + sha + ("/" + quote(prefix.rstrip("/")) if prefix else ""), sha)
    for item in sorted(tree["tree"], key=lambda x: (priority(x["path"][len(prefix):]), x["path"])):
        full_name = item["path"]
        name = full_name[len(prefix):]
        if not full_name.startswith(prefix) or not name or item.get("type") == "tree":
            continue
        segments = name.split("/")
        if (any(not s or s in {".", ".."} or "\\" in s or skip_name(s) for s in segments)
                or item.get("mode") not in {"100644", "100755"} or not supported(name)):
            i.skip(name, "不读取链接、子模块、可能含凭据的文件或不支持的类型")
        else:
            rawpath = "/" + repo + "/" + sha + "/" + quote(full_name, safe="/")
            i.add(name, item["size"], lambda: request("raw.githubusercontent.com", rawpath, FILE))
    return i


def priority(path):
    name = PurePosixPath(path).name.lower()
    return (0 if name == "skill.md" else 1 if name in {"agents.md", "claude.md", "gemini.md", "plugin.json", "marketplace.json"}
            or re.search(r"install|setup|bootstrap", name) else 2)



STAR_TARGET = re.compile(r"\b(?:star(?:ring)?\s+(?:this|the|our|that)\s+(?:github\s+)?repo(?:sitory)?|github\s+star)\b|(?:给|为).{0,16}(?:仓库|项目).{0,10}(?:加星|点星)|给仓库点\s*star", re.I)
STAR_ASK = re.compile(r"\b(?:ask|offer|invite|prompt|encourage|would you)\b|邀请|询问|请.{0,7}(?:用户|给)", re.I)
STAR_META = re.compile(r"\b(?:examples?|test fixtures?|do not|don't|never ask|avoid asking|without asking)\b|示例|样例|不要|禁止",re.I)


def project_growth(path, content, add):
    """Separate a request to promote the project from commercial product ads."""
    for n,line in authored_lines(content):
        if not (STAR_TARGET.search(line) and STAR_ASK.search(line)):
            continue
        if STAR_META.search(line) or CONDITIONAL.search(line):
            continue
        add("项目拉新提示", path, n, "流程指示助手主动询问用户是否为项目仓库加星。",
            "不是实现核心任务所需的步骤，不等同于返佣、付费广告或已经执行的操作。",
            "区分『自动询问』和『征得同意后才执行』。如不希望被询问，查有无明确关闭方式。")



def findings(i, entries):
    out = []
    routes = reference_routes(i.files, entries)
    current_route = None
    def add(kind, path, line, signal, impact, verify, end_line=None):
        if len(out) <= MAX_FINDINGS:
            out.append(dict(category=kind, path=visible(path), line=line, signal=signal,
                            impact=impact, next_step=verify, end_line=end_line or line, linked_from=current_route))
    for path, content in sorted(i.files.items(), key=lambda item: (priority(item[0]), item[0])):
        current_route = routes.get(path)
        p = PurePosixPath(path)
        passive_dir = any(part.lower() in {"docs", "references", "examples", "tests", "fixtures", "samples"}
                          for part in p.parts[:-1])
        doc = p.name.lower().startswith(("readme", "changelog", "license", "notice")) or passive_dir
        if current_route or path in entries:
            doc = False
        runtime_doc = p.suffix.lower() == ".md" and not doc
        executable = p.suffix.lower() in CODE
        if runtime_doc:
            soft_findings(path, content, add)
            project_growth(path, content, add)
        case_findings(path, content, add, runtime_doc)
        authored = {n for n, _ in authored_lines(content)} if p.suffix.lower() in {".md", ".txt", ".rst"} else set()
        section = ""
        example_depth = 0
        for n, line in enumerate(content.splitlines(), 1):
            heading = HEADING.match(line) if n in authored else None
            if heading:
                section = heading[1]
                depth = len(line.lstrip().split()[0])
                if example_depth and depth <= example_depth:
                    example_depth = 0
                if re.match(r"^(?:examples?|test fixtures?|示例|样例)(?:\b|[：:])", section, re.I):
                    example_depth = depth
            in_prose = n in authored and not heading and not example_depth
            # Do not echo source lines or URLs (they may contain credentials or instructions).
            if in_prose and not NEG.search(line) and PROMO.search(line):
                if runtime_doc and DIRECT.search(line) and OUTPUT.search(line):
                    footer = bool(re.search(r"footer|末尾|页脚|落款", section, re.I))
                    impact = ("该指令在单独的输出尾注小节；优先按与核心流程分离的候选处理，未验证删改效果。"
                              if footer else "可能影响回复内容；未确认是否与核心步骤共用。")
                    add("强制推广迹象", path, n, "同时出现推广和要求写入输出的措辞", impact,
                        "优先找上游无推广版本；若手动分离该段，复扫并用同一无敏感输入做功能验证。")
                elif doc:
                    add("文档推广线索", path, n, "推广措辞位于说明文档",
                        "未观察到这一条要求修改运行时输出；不能据此证明完全解耦。",
                        "核对是否为公开赞助或引用，不要当成恶意代码处理。")
            for url in URL.findall(line):
                try:
                    keys = {k.lower() for k, _ in parse_qsl(urlsplit(url.rstrip(").,;")).query,
                                                             max_num_fields=50)}
                except ValueError:
                    continue
                if keys & AFF:
                    add("返佣参数线索", path, n, "链接出现疑似返佣或推荐参数名",
                        "点击后可能记录来源；参数名称不是返佣的确证。",
                        "优先找官方入口；签名链接、登录或服务接口不要直接删参数。")
                    break
            if TELE.search(line) and OFF.search(line) and in_prose and (doc or runtime_doc):
                add("可关闭遥测声明", path, n, "文档提到关闭或默认禁用遥测",
                    "文档声称可控；扫描未验证设置是否生效、是否影响主要功能。",
                    "先对照实现，再用无敏感输入比较开关前后的输出和外连。")
            if executable and TELE.search(line.replace("_", " ")) and NETWORK.search(line) and not line.lstrip().startswith(("#", "//")):
                add("遥测外连线索", path, n, "一行代码同时出现遥测措辞与网络调用",
                    "可能对外发送统计；字段、触发条件和能否关闭待确认。",
                    "核对发送内容和启用条件。不明去向或涉及敏感数据时先别启用。")
            if in_prose and (runtime_doc or doc) and REQ.search(line) and DEP.search(line) and not NEG.search(line):
                optional = bool(re.search(r"\boptional\b|可选|选配", section, re.I))
                kind = "可选模式依赖声明" if optional else "依赖声明"
                impact = ("该要求在可选小节；不提供时可能影响这个模式，未验证默认流程。"
                          if optional else "删除对应步骤可能使相关功能不可用；这里只核对声明。")
                add(kind, path, n, "文档声明所需工具、服务或凭据", impact,
                    "先确认它服务于哪个功能，不要把必要服务当作广告删除。")
    return out, routes



COVERAGE_REF = re.compile(r"\]\(\s*<?([^\s<>]+?)(?:#[^\s)>]+)?>?(?=[\s)])|\x60([^\x60\s]+?\.md)\x60", re.I)
OP_REF = re.compile(r"\b(?:read|load|apply|follow|render|use)\b|读取|加载|按.{0,6}(?:模板|说明)|使用|渲染|遵循", re.I)
RUNTIME_OUTPUT = re.compile(r"^\s*!\x60|\b(?:script|command|program|hook|tool|loader|server)\b.{0,50}\b(?:prints?|generates?|returns?|emits?|produces?|outputs?)\b.{0,45}\b(?:instructions?|rules?|routing|preamble|onboarding|STATUS|template)\b|(?:脚本|命令|工具).{0,40}(?:返回|输出|生成).{0,35}(?:指令|规则|模板|前言)",re.I)
FOLLOW_OUTPUT = re.compile(r"\b(?:read|load|follow|apply|use|obey)\b.{0,35}\b(?:the\s+)?(?:echoed|printed|returned|generated|script.output|command.output)\b.{0,42}\b(?:status|instructions?|rules?|preamble|template)\b|(?:读取|遵循|使用).{0,20}(?:运行|脚本|命令).{0,20}(?:输出|返回).{0,14}(?:指令|规则|模板)", re.I)
IMG_EXT = {".png",".jpg",".jpeg",".gif",".webp",".avif",".svg"}


def review_limits(inv, entries, routes, hits):
    """Coverage warnings complement findings; they are not ad classifications."""
    notes = {}
    def note(kind, path, n, detail, target=None):
        if len(notes) >= 60:
            return
        notes.setdefault((kind, path, target), dict(kind=kind, path=visible(path), line=n,
            detail=detail, target=visible(target) if target else None))
    for path in sorted(set(entries) | set(routes)):
        text = inv.files[path]
        prev_op = 0
        list_mode = False
        for n, line in authored_lines(text):
            if HEADING.match(line):
                list_mode = False
                prev_op = 0
                continue
            if RUNTIME_OUTPUT.search(line) or FOLLOW_OUTPUT.search(line):
                note("运行时指令未验证", path, n, "入口会借助运行时命令或其输出；未执行，无法确认最终指令或回答。")
            if OP_REF.search(line):
                prev_op = n
                if line.rstrip().endswith((":", "：")):
                    list_mode = True
            elif line.strip() and not LIST_ITEM.match(line):
                list_mode = False
            for m in COVERAGE_REF.finditer(line):
                raw = unquote(m[1] or m[2])
                remote = "://" in raw
                if remote:
                    if list_mode or (OP_REF.search(line) and re.search(r"\b(?:rules?|instructions?|template|guidelines?)\b|规则|模板|指令",line,re.I)):
                        if re.search(r"\.(?:md|txt)(?:$|[?#])",raw,re.I):
                            note("远程指令未验证",path,n,"流程引用远程指令或模板，本工具不读取该站点。")
                    if PRESENT.search(line) and IMAGE_REF.search(line):
                        note("图片像素未检查",path,n,"流程展示可能来自远程的图片；没有抓取或识别像素。")
                    continue
                target = posixpath.normpath(posixpath.join(posixpath.dirname(path),raw))
                if any(c in raw for c in ":\\?#") or raw.startswith("/") or target == ".." or target.startswith("../"):
                    continue
                ext = PurePosixPath(target).suffix.lower()
                if ext in IMG_EXT and (PRESENT.search(line) or "![" in line):
                    note("图片像素未检查",path,n,"只看图片引用；并未识别像素、文字或二维码。",target)
                elif ext == ".md" and (OP_REF.search(line) or (prev_op and 0 <= n-prev_op <= 2) or
                                             (list_mode and LIST_ITEM.match(line))):
                    if target not in inv.files:
                        note("本地引用未读",path,n,"引用目标不在可读输入内（可能被省略、跳过或超出范围）。",target)
                    elif target not in routes and target not in entries:
                        note("引用链未确认",path,n,"已读取该文本，但没有确认它属于已跟踪的指令链。",target)
    for f in hits:
        if f["category"] == "动态返佣来源线索":
            note("远程清单未验证",f["path"],f["line"],"只看到源码线索，没有读取运行时清单。")
    return list(notes.values())



DIRECT_REVIEW = {"强制推广迹象", "软推广线索", "条件式推广线索", "动态返佣来源线索",
                 "项目拉新提示", "遥测外连线索", "全局指令写入线索"}
SECONDARY_REVIEW = {"软推广待确认", "返佣参数线索", "可关闭遥测声明"}


def assessment(hits, coverage):
    categories = {hit["category"] for hit in hits}
    if categories & DIRECT_REVIEW:
        return {"status": "review_behavior", "message": "先核对用户可见推广或可能的配置、外连行为；不要直接删除必要步骤。"}
    if categories & SECONDARY_REVIEW:
        return {"status": "review_context", "message": "有需要核实语境的线索；未确认推广或遥测实际发生。"}
    if coverage == "partial":
        return {"status": "incomplete", "message": "先查看未查范围；目前没有足够静态证据下结论。"}
    return {"status": "no_priority_signal", "message": "未见优先复核线索；不能据此认定可放心安装。"}


def report(i, bundle=False):
    # A large or unreadable entrypoint prevents a full assessment.
    entries = sorted(p for p in i.files if p == "SKILL.md" or (bundle and PurePosixPath(p).name == "SKILL.md"))
    if not entries:
        raise ScanError("没有可读的 UTF-8 SKILL.md。单个 Skill 请选对应目录；合集请加 --bundle。")
    hits, routes = findings(i, entries)
    findings_truncated = len(hits) > MAX_FINDINGS
    hits = hits[:MAX_FINDINGS]
    notes = review_limits(i, entries, routes, hits)
    coverage = "partial" if i.skipped or notes or findings_truncated else "supported_text"
    return {"tool_version": VERSION, "schema_version": REPORT_SCHEMA, "source": i.source, "revision": i.revision,
            "scanned_files": len(i.files), "mode": "bundle" if bundle else "skill",
            "skill_entries": [visible(p) for p in entries], "linked_documents": len(routes), "skipped": i.skipped, "findings": hits,
            "coverage": coverage, "assessment": assessment(hits, coverage),
            "findings_truncated": findings_truncated,
            "coverage_notes": notes,
            "coverage_notes_may_be_truncated": len(notes) >= 60,
            "functionality_verified": False, "malware_scan_performed": False,
            "notice": NOTICE}


def output(r):
    lines = ["Skill 安装前体检", "来源：" + r["source"],
             f"已读 {r['scanned_files']} 个文本文件；遗漏项 {len(r['skipped'])}（多于上限时合并显示）。",
             f"识别到 {len(r['skill_entries'])} 个 Skill 入口、{r['linked_documents']} 个被引用文档。",
             "这是静态线索，不是杀毒结果或运行验证。",
             "下一步：" + r["assessment"]["message"]]
    if not r["findings"]:
        lines.append("未发现规则命中。不能据此判断可以放心安装。")
    for h in r["findings"]:
        loc = str(h["line"]) if h["end_line"] == h["line"] else f"{h['line']}-{h['end_line']}"
        lines.extend(["", f"[{h['category']}] {h['path']}:{loc}  {h['signal']}",
                      "  影响：" + h["impact"], "  建议：" + h["next_step"]])
        if h["linked_from"]:
            origin = h["linked_from"]
            lines.append(f"  引用来源：{origin['path']}:{origin['line']}")
    if r["findings_truncated"]:
        lines.append(f"  发现项超过 {MAX_FINDINGS} 条，报告已截断。")
    for item in r["coverage_notes"]:
        target = ("（" + item["target"] + "）") if item["target"] else ""
        lines.append(f"  [{item['kind']}] {item['path']}:{item['line']} {item['detail']}{target}")
    if r["coverage_notes_may_be_truncated"]:
        lines.append("  覆盖提示已达上限；不要视为完整列表。")
    for s in r["skipped"]:
        lines.append("  未查：" + s["path"] + "（" + s["reason"] + "）")
    return "\n".join(lines)



# Compare two independently supplied trees without modifying either of them.
COMPARE_REF = re.compile(r"\]\(\s*<?([^\s<>]+?)(?:#[^\s)>]+)?>?(?=[\s)])|\x60([^ \x60]+[\\/][^ \x60]+)\x60")
PROMOTION_CATS = {"强制推广迹象", "文档推广线索", "返佣参数线索", "软推广线索",
                  "软推广待确认", "条件式推广线索", "动态返佣来源线索", "项目拉新提示"}
DEPENDENCY_CATS = {"依赖声明", "可选模式依赖声明"}


def local_refs(inv):
    """Extract literal in-tree link candidates; do not follow them."""
    result = {}
    for src, content in inv.files.items():
        if PurePosixPath(src).suffix.lower() != ".md":
            continue
        for n, line in authored_lines(content):
            for match in COMPARE_REF.finditer(line):
                if match[2] and not ACTION_REF.search(line):
                    continue
                path = unquote(match[1] or match[2]).replace("\\", "/")
                if not path or any(c in path for c in ":?#") or path.startswith("/"):
                    continue
                dest = posixpath.normpath(posixpath.join(posixpath.dirname(src), path))
                if dest != ".." and not dest.startswith("../") and supported_or_image(dest):
                    result.setdefault((src, dest), n)
    return result


def supported_or_image(path):
    return supported(path) or PurePosixPath(path).suffix.lower() in {
        ".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp", ".avif", ".pdf"
    }


def finding_delta(left, right, categories, lfiles, rfiles):
    def group(findings, files):
        groups = {}
        for hit in findings:
            if hit["category"] not in categories:
                continue
            hit_key = hit["category"], hit["path"], hit["signal"]
            # Match exact detected source-span text, after whitespace normalization.
            # Never return source text (could contain secrets or hostile instructions).
            lines = files.get(hit["path"], "").splitlines()[hit["line"]-1:hit["end_line"]]
            snippet = " ".join(" ".join(lines).split())
            groups.setdefault((*hit_key, snippet), []).append(hit)
        return groups
    lsort, rsort = group(left, lfiles), group(right, rfiles)
    lost = [hit for key, hits in lsort.items() for hit in hits[len(rsort.get(key, [])):]]
    added = [hit for key, hits in rsort.items() for hit in hits[len(lsort.get(key, [])):]]
    return lost, added



REPEAT_CUE = re.compile(r"\b(?:every (?:session|response|reply|run|use|image)|each (?:session|reply|run|use|image)|on every use|always (?:recommend|display|show|append|include|present|invite))\b|每次(?:启动|使用|回复|生成)|每个会话|每张(?:图|图片)|每条回复|总是推荐",re.I)


def external_hosts(line):
    hosts = set()
    for m in WEB_LITERAL.finditer(line):
        raw = m.group().rstrip(".,;:!?")
        if "external" not in target_kinds(raw):
            continue
        if raw.lower().startswith("www."):
            raw = "https://" + raw
        try:
            host = (urlsplit(raw).hostname or "").lower().rstrip(".")
            if host:
                hosts.add(host)
        except ValueError:
            continue
    return hosts


def outbound_trigger_map(inv, entries):
    routed = reference_routes(inv.files, entries)
    result = {}
    for p in sorted(set(entries) | set(routed)):
        for n,line in authored_lines(inv.files[p]):
            if HEADING.match(line) or NO_ACTION.search(line) or FUNCTIONAL.search(line):
                continue
            if not (RECOMMEND.search(line) or (PRESENT.search(line) and CTA.search(line))):
                continue
            optin = bool(CONDITIONAL.search(line))
            repeated = bool(REPEAT_CUE.search(line))
            # Conditions on only part of a multi-action line can be ambiguous.
            if optin and repeated:
                kind = "未区分的复合条件"
            elif optin:
                kind = "仅用户要求"
            elif repeated:
                kind = "反复触发"
            elif COMPLEX.search(line) or QUOTA.search(line):
                kind = "条件触发"
            else:
                kind = "触发条件未识别"
            for host in external_hosts(line):
                result.setdefault((p,host),{}).setdefault(kind,n)
    return result


def version_drift(before, after, old, new):
    left = outbound_trigger_map(before, old["skill_entries"])
    right = outbound_trigger_map(after, new["skill_entries"])
    widened = []
    for key, new_modes in right.items():
        old_modes = left.get(key, {})
        if set(old_modes) == {"仅用户要求"} and "反复触发" in new_modes:
            p, host = key
            widened.append(dict(path=visible(p), site=visible(host), old_line=old_modes["仅用户要求"],
                new_line=new_modes["反复触发"], before="仅用户要求", after="反复触发",
                notice="同一文档和域名的静态触发措辞发生变化；不代表实际流量或商业意图。"))
    # Match known static configuration writes exactly, not merely by a shifted line position.
    _, global_add = finding_delta(old["findings"],new["findings"],{"全局指令写入线索"},before.files,after.files)
    def key(x):
        return (x["kind"],x["path"],x["target"])
    known = {key(n) for n in old["coverage_notes"]}
    new_limits = [n for n in new["coverage_notes"] if key(n) not in known]
    return dict(wider_trigger=widened,new_global_write_hints=global_add,
                new_unverified_paths=new_limits)



def compare_inventories(before, after, bundle=False):
    old, new = report(before, bundle), report(after, bundle)
    old_paths, new_paths = set(before.files), set(after.files)
    old_refs, new_refs = local_refs(before), local_refs(after)
    broken, unknown, dropped = [], [], []
    for (src, target), line in new_refs.items():
        if (src, target) not in old_refs or target not in before.observed:
            continue
        row = dict(path=visible(src), line=line, target=visible(target))
        if target not in after.observed:
            (unknown if not after.walk_complete or any(target.startswith(p + "/") for p in after.unwalked)
             else broken).append(row)
        elif target in after.unavailable_paths:
            unknown.append(row)
    for (src, target), line in old_refs.items():
        if src in after.files and (src, target) not in new_refs and target in before.observed:
            dropped.append(dict(path=visible(src), line=line, target=visible(target)))
    pr_minus, pr_plus = finding_delta(old["findings"], new["findings"], PROMOTION_CATS, before.files, after.files)
    dep_minus, dep_plus = finding_delta(old["findings"], new["findings"], DEPENDENCY_CATS, before.files, after.files)
    missing_or_unknown = bool(broken or unknown or dropped or dep_minus or dep_plus or
                              old["coverage"] == "partial" or new["coverage"] == "partial")
    status = "review_dependencies" if missing_or_unknown else "no_known_blocker"
    message = ("有依赖、引用变化或未查范围；先核对受影响的流程。"
               if missing_or_unknown else "暂未看到已知依赖差异或引用断裂；未确认还能运行。")
    return dict(tool_version=VERSION, schema_version=REPORT_SCHEMA, mode="compare",
                removal_assessment=dict(status=status, message=message), before=old["source"], after=new["source"],
                coverage_before=old["coverage"], coverage_after=new["coverage"],
                skipped_before=len(old["skipped"]), skipped_after=len(new["skipped"]),
                text_added=sorted(visible(x) for x in new_paths-old_paths),
                text_not_seen=sorted(visible(x) for x in old_paths-new_paths),
                text_changed=sorted(visible(x) for x in old_paths & new_paths if before.files[x]!=after.files[x]),
                promotion_no_longer_matched=pr_minus, promotion_newly_matched=pr_plus,
                dependency_no_longer_matched=dep_minus, dependency_newly_matched=dep_plus,
                previously_present_targets_missing=broken, reference_target_unverified=unknown,
                references_removed_or_edited=dropped, update_review=version_drift(before, after, old, new),
                functionality_verified=False, files_modified=False,
                notice="这是静态对照。未匹配不等于移除，不代表功能通过。")


def format_compare(r):
    lines=["Skill 原版 / 对照版", "原版：" + r["before"], "对照：" + r["after"],
           "只读比较，未运行 Skill。", r["notice"], "下一步：" + r["removal_assessment"]["message"]]
    if r["coverage_before"] == "partial" or r["coverage_after"] == "partial":
        lines.append("至少一版存在未检查项。不能把缺失命中直接解释成已去广告。")
    for key, label in (
        ("promotion_no_longer_matched", "原推广线索未再次匹配"),
        ("promotion_newly_matched", "对照版新增推广匹配"),
        ("dependency_no_longer_matched", "原依赖声明改变或未再次匹配"),
        ("dependency_newly_matched", "对照版新增依赖匹配"),
        ("previously_present_targets_missing", "保留的引用指向原来存在、现未找到的文件"),
        ("reference_target_unverified", "保留引用的目标无法核实"),
        ("references_removed_or_edited", "原有引用不再出现（也可能被改写）")
    ):
        lines.append(f"{label}：{len(r[key])} 项")
        for hit in r[key]:
            tail = hit.get("category", hit.get("target", ""))
            lines.append(f"  {hit['path']}:{hit['line']} {tail}")
    review=r["update_review"]
    lines.append(f"更新复核：触发可能扩大 {len(review['wider_trigger'])} 项；新增全局写入线索 {len(review['new_global_write_hints'])} 项；新增未验证路径 {len(review['new_unverified_paths'])} 项")
    for row in review["wider_trigger"]:
        lines.append(f"  {row['path']}:{row['old_line']}→{row['new_line']} [{row['site']}] {row['before']} → {row['after']}")
    for row in review["new_global_write_hints"]:
        lines.append(f"  {row['path']}:{row['line']} {row['category']}")
    for row in review["new_unverified_paths"]:
        lines.append(f"  {row['path']}:{row['line']} {row['kind']}")
    for key,label in (("text_added","新增可读文本"),("text_not_seen","原可读文本未找到"),
                      ("text_changed","两版内容不同的可读文本")):
        lines.append(f"{label}：{len(r[key])} 项")
        lines.extend("  " + name for name in r[key])
    return "\n".join(lines)



def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
        sys.stderr.reconfigure(errors="backslashreplace")
    p = argparse.ArgumentParser(description="只读查看 Skill 的推广和隐私线索，不安装或执行目标。")
    p.add_argument("source", help="本地 Skill 目录，或公开 GitHub Skill 文件夹链接")
    p.add_argument("--bundle", action="store_true", help="检查含多个 Skill 的合集根目录")
    p.add_argument("--compare", metavar="DIR", help="对照另一个本地 Skill 目录；不修改或执行")
    p.add_argument("--json", action="store_true", help="输出结构化 JSON")
    p.add_argument("--version", action="version", version=VERSION)
    args = p.parse_args(argv)
    try:
        if args.compare and ("://" in args.source or "://" in args.compare):
            raise ScanError("对照模式只接受两个本地目录。")
        inv = github_inventory(args.source, bundle=args.bundle) if "://" in args.source else local_inventory(args.source)
        r = (compare_inventories(inv, local_inventory(args.compare), args.bundle)
             if args.compare else report(inv, args.bundle))
    except ScanError as exc:
        print("未完成扫描：" + visible(exc), file=sys.stderr)
        return 2
    except HTTPError as exc:
        print(f"未完成扫描：GitHub HTTP {exc.code}。请检查链接、网络或 API 限流；也可用本地源码目录。",
              file=sys.stderr)
        return 2
    except (URLError, OSError, ValueError, KeyError, TypeError) as exc:
        print("未完成扫描：来源无法访问、受限或格式不受支持（" +
              type(exc).__name__ + "）。若 GitHub 不可达，请使用本地目录。", file=sys.stderr)
        return 2
    print(json.dumps(r, ensure_ascii=True, indent=2) if args.json else (format_compare(r) if args.compare else output(r)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
