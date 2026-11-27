"""Lightweight rule-based classification of questions and code.

Used for: metadata filtering in RAG, analytics (top languages / topics),
and telling the LLM which language a snippet is in. Rules are cheap,
deterministic and free — no extra LLM call per message.
"""
import re
from collections import Counter

# (pattern, weight). Patterns are matched case-insensitively unless prefixed (?-i).
LANGUAGE_PATTERNS: dict[str, list[tuple[str, int]]] = {
    "python": [
        (r"\bpython\b|\bpy\b|\bpip\b|\bdjango\b|\bflask\b|\bfastapi\b|\bpandas\b|\bnumpy\b", 3),
        (r"^\s*def \w+\(.*\)\s*:", 4), (r"^\s*(from \w[\w.]* )?import \w+", 2),
        (r"\bprint\(", 1), (r"\bself\b", 1), (r"\belif\b", 3), (r"__init__|__name__", 3),
        (r"\blambda\b", 1), (r"\bNone\b|\bTrue\b|\bFalse\b", 1), (r"\blist comprehension\b", 3),
    ],
    "java": [
        (r"\bjava\b|\bjvm\b|\bspring\b|\bjdk\b", 3), (r"public static void main", 5),
        (r"System\.out\.print", 5), (r"\bpublic class\b", 3), (r"\bArrayList<|HashMap<", 3),
        (r"\b(extends|implements)\b", 1), (r"@Override", 3),
    ],
    "c": [
        (r"(?-i:\bC\b)(?! ?\+\+|#)", 2), (r"\bc language\b|\bc programming\b", 4),
        (r"#include\s*<(stdio|stdlib|string)\.h>", 5), (r"\bprintf\(|\bscanf\(", 2),
        (r"\bmalloc\(|\bfree\(|\bcalloc\(", 2),
    ],
    "cpp": [
        (r"c\+\+|\bcpp\b", 4), (r"#include\s*<(iostream|vector|bits/stdc\+\+\.h|string|map)>", 5),
        (r"std::|\bcout\s*<<|\bcin\s*>>", 4), (r"\busing namespace std\b", 5),
        (r"\btemplate\s*<", 2), (r"\bvector<", 2),
    ],
    "javascript": [
        (r"\bjavascript\b|\bjs\b|\bnode(\.js|js)?\b|\bnpm\b|\bexpress\b", 3),
        (r"\bconsole\.log\(", 4), (r"\b(const|let)\s+\w+\s*=", 2), (r"=>", 1),
        (r"\bfunction\s+\w+\s*\(", 2), (r"\bdocument\.|\bwindow\.", 3),
        (r"\bpromise\b|\basync\b|\bawait\b", 1), (r"===|!==", 2),
    ],
    "typescript": [
        (r"\btypescript\b|\bts\b", 3), (r"\binterface\s+\w+\s*\{", 2),
        (r":\s*(string|number|boolean)\b", 3),
    ],
    "sql": [
        (r"\bsql\b|\bmysql\b|\bpostgres(ql)?\b|\bsqlite\b|\bquery\b", 2),
        (r"\bselect\b[\s\S]+\bfrom\b", 4), (r"\b(inner|left|right|full) join\b", 4),
        (r"\bgroup by\b|\border by\b|\bhaving\b", 3),
        (r"\b(insert into|update \w+ set|delete from|create table)\b", 4),
    ],
    "go": [(r"\bgolang\b|\bgo language\b", 4), (r"^package main", 5), (r"\bfmt\.Print", 4)],
    "rust": [(r"\brust\b|\bcargo\b", 3), (r"\bfn main\(\)", 5), (r"\blet mut\b", 4), (r"println!", 4)],
    "csharp": [(r"c#|\bcsharp\b|\.net\b", 4), (r"Console\.WriteLine", 5), (r"\busing System;", 5)],
    "kotlin": [(r"\bkotlin\b", 4), (r"\bfun main\(", 4), (r"\bval \w+\s*=", 1)],
    "php": [(r"\bphp\b|\blaravel\b", 4), (r"<\?php", 6), (r"\$\w+\s*=", 1)],
    "html": [(r"\bhtml\b", 2), (r"<(div|span|html|body|head)\b", 3)],
    "css": [(r"\bcss\b|\btailwind\b|\bflexbox\b", 3), (r"\{[^}]*:\s*[^;]+;[^}]*\}", 1)],
    "bash": [(r"\bbash\b|\bshell script\b", 4), (r"^#!/bin/(ba)?sh", 6)],
}

TOPIC_PATTERNS: dict[str, list[tuple[str, int]]] = {
    "dsa": [
        (r"\balgorithm|\bdata structure|\bdsa\b", 4),
        (r"\barray|\blinked list|\bstack\b|\bqueue\b|\bheap\b|\bhash ?(map|table)\b|\btrie\b", 2),
        (r"\btree\b|\bbst\b|\bgraph\b|\bbfs\b|\bdfs\b|\bdijkstra|\btopological", 3),
        (r"\bsort(ing)?\b|\bbinary search\b|\brecursion\b|\bdynamic programming\b|\bdp\b|\bgreedy\b", 3),
        (r"\bbacktracking\b|\bsliding window\b|\btwo pointers?\b|\bbig ?o\b|\btime complexity\b", 3),
    ],
    "dbms": [
        (r"\bdbms\b|\bdatabase\b|\brdbms\b", 4),
        (r"\bnormali[sz]ation\b|\b[1-3]nf\b|\bbcnf\b|\bacid\b|\btransaction", 4),
        (r"\bindex(es|ing)?\b|\bprimary key\b|\bforeign key\b|\ber diagram\b|\bjoin", 2),
        (r"\bconcurrency control\b|\bdeadlock\b|\bisolation level\b|\bschema\b", 2),
    ],
    "os": [
        (r"(?-i:\bOS\b)", 4), (r"\boperating systems?\b|\bkernel\b", 4),
        (r"\bprocess(es)?\b|\bthreads?\b|\bscheduling\b|\bcpu schedul", 2),
        (r"\bdeadlock\b|\bsemaphore\b|\bmutex\b|\bcritical section\b|\brace condition\b", 3),
        (r"\bpaging\b|\bsegmentation\b|\bvirtual memory\b|\bpage fault\b|\bthrashing\b", 4),
        (r"\bcontext switch|\bsystem call|\bfile system\b", 3),
    ],
    "networks": [
        (r"\bcomputer network|\bnetworking\b|\bcn\b", 4),
        (r"\btcp\b|\budp\b|\bip address\b|\bipv[46]\b|\bosi\b|\btcp/ip\b", 4),
        (r"\bhttps?\b|\bdns\b|\bdhcp\b|\barp\b|\bsubnet|\brouting\b|\brouter\b|\bswitch\b", 2),
        (r"\bhandshake\b|\bcongestion\b|\bflow control\b|\bsocket\b|\bmac address\b", 3),
    ],
    "react": [
        (r"\breact\b|\bjsx\b|\bnext\.?js\b", 5),
        (r"\buse(State|Effect|Memo|Callback|Ref|Context|Reducer)\b", 5),
        (r"\bcomponent\b|\bprops\b|\bvirtual dom\b|\bredux\b|\bhooks?\b", 2),
    ],
    "oop": [
        (r"\boop\b|\bobject[- ]oriented\b", 5),
        (r"\binheritance\b|\bpolymorphism\b|\bencapsulation\b|\babstraction\b", 4),
        (r"\bclass(es)?\b|\binterface\b|\boverrid|\boverload", 1),
    ],
    "web": [
        (r"\brest(ful)? api\b|\bapi\b|\bhttp\b|\bcors\b|\bjwt\b|\bauthentication\b", 2),
        (r"\bfrontend\b|\bbackend\b|\bweb\b|\bajax\b|\bfetch\b|\baxios\b", 2),
    ],
    "devops": [
        (r"\bdocker\b|\bkubernetes\b|\bk8s\b|\bci/cd\b|\bjenkins\b|\bgit(hub)?\b|\bdeploy", 3),
    ],
    "ml": [
        (r"\bmachine learning\b|\bdeep learning\b|\bneural network|\bml\b|\bllm\b|\brag\b", 4),
        (r"\bregression\b|\bclassification\b|\bembedding|\btransformer", 2),
    ],
}

# Subjects that have a section in the built-in knowledge base.
KB_SUBJECTS = ("python", "java", "c", "cpp", "javascript", "react", "sql", "dsa", "dbms",
               "os", "networks")

FENCE_LANG = re.compile(r"```\s*([A-Za-z+#]+)")
FENCE_ALIASES = {
    "py": "python", "python3": "python", "js": "javascript", "jsx": "javascript",
    "ts": "typescript", "tsx": "typescript", "c++": "cpp", "cc": "cpp", "cs": "csharp",
    "c#": "csharp", "sh": "bash", "shell": "bash", "golang": "go", "mysql": "sql",
}


def _compile(table):
    out = {}
    for label, pats in table.items():
        compiled = []
        for pat, w in pats:
            # IGNORECASE globally; a "(?-i:...)" group switches it off locally.
            compiled.append((re.compile(pat, re.MULTILINE | re.IGNORECASE), w))
        out[label] = compiled
    return out


_LANG = _compile(LANGUAGE_PATTERNS)
_TOPIC = _compile(TOPIC_PATTERNS)


def _score(text: str, table) -> Counter:
    scores: Counter = Counter()
    for label, pats in table.items():
        for rx, w in pats:
            hits = len(rx.findall(text))
            if hits:
                scores[label] += w * min(hits, 3)  # cap so one repeated token can't dominate
    return scores


def detect_language(text: str, min_score: int = 3) -> str | None:
    """Most likely programming language mentioned in / written in `text`."""
    if not text:
        return None
    fence = FENCE_LANG.search(text)
    if fence:
        tag = fence.group(1).lower()
        tag = FENCE_ALIASES.get(tag, tag)
        if tag in LANGUAGE_PATTERNS:
            return tag
    scores = _score(text, _LANG)
    # React code is JavaScript
    if not scores and re.search(r"\buse(State|Effect)\b|\breact\b", text, re.I):
        return "javascript"
    if not scores:
        return None
    label, best = scores.most_common(1)[0]
    return label if best >= min_score else None


def detect_topic(text: str, min_score: int = 3) -> str | None:
    if not text:
        return None
    scores = _score(text, _TOPIC)
    if not scores:
        return None
    label, best = scores.most_common(1)[0]
    return label if best >= min_score else None


def classify(text: str) -> tuple[str | None, str | None]:
    """(language, topic) for a question or code snippet."""
    language = detect_language(text)
    topic = detect_topic(text)
    if topic == "react" and language is None:
        language = "javascript"
    return language, topic


def kb_subject(language: str | None, topic: str | None) -> str | None:
    """Map a classification onto a knowledge-base subject (topic wins)."""
    if topic in KB_SUBJECTS:
        return topic
    if language in KB_SUBJECTS:
        return language
    return None
