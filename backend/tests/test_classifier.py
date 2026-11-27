"""Module 3: language / topic detection used for filtering and analytics."""
import pytest

from app.ai.classifier import classify, detect_language, detect_topic, kb_subject


@pytest.mark.parametrize("text,expected", [
    ("def add(a, b):\n    return a + b\nprint(add(1, 2))", "python"),
    ("public class Main {\n public static void main(String[] args) {\n"
     "  System.out.println(\"hi\");\n }\n}", "java"),
    ("#include <stdio.h>\nint main(void) { printf(\"%d\", 1); return 0; }", "c"),
    ("#include <iostream>\nusing namespace std;\nint main(){ cout << 1; }", "cpp"),
    ("const x = [1,2].map(n => n * 2);\nconsole.log(x);", "javascript"),
    ("SELECT name, COUNT(*) FROM users u INNER JOIN orders o ON o.uid = u.id GROUP BY name",
     "sql"),
    ("```rust\nfn main() {}\n```", "rust"),
    ("How do list comprehensions work in Python?", "python"),
    ("What is the difference between HashMap and TreeMap in Java?", "java"),
])
def test_detect_language(text, expected):
    assert detect_language(text) == expected


@pytest.mark.parametrize("text,expected", [
    ("Explain the four conditions for deadlock and how semaphores help", "os"),
    ("What is the TCP three-way handshake?", "networks"),
    ("Explain 3NF and BCNF normalization with ACID transactions", "dbms"),
    ("What is the time complexity of binary search vs linear search?", "dsa"),
    ("When does useEffect run in React?", "react"),
    ("Explain polymorphism and inheritance in object-oriented programming", "oop"),
])
def test_detect_topic(text, expected):
    assert detect_topic(text) == expected


def test_unrelated_text_has_no_labels():
    assert classify("What a lovely sunny day for a picnic") == (None, None)


def test_react_implies_javascript_and_kb_subject():
    lang, topic = classify("Why does my React useState not update immediately?")
    assert (lang, topic) == ("javascript", "react")
    assert kb_subject(lang, topic) == "react"
    assert kb_subject("python", None) == "python"
    assert kb_subject("go", "web") is None


def test_lowercase_os_in_code_is_not_operating_systems():
    assert detect_topic("import os\nos.path.join('a', 'b')") != "os"
