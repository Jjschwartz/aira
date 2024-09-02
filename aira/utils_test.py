from aira.utils import parse_completion_tag


def test_parse_completion_tag_good():
    tag = "test_tag"
    content = "I'm <x>some text\nwith</x> newlines and nested tags."

    completion = f"<{tag}>{content}</{tag}>Yet more content."
    parsed_content = parse_completion_tag(completion, tag)
    assert len(parsed_content) == 1
    assert parsed_content[0] == content

    # test empty content
    completion = f"<{tag}></{tag}>"
    parsed_content = parse_completion_tag(completion, tag)
    assert len(parsed_content) == 1
    assert parsed_content[0] == ""


def test_parse_completion_tag_bad():
    tag = "test_tag"
    content = "I'm <x>some text\nwith</x> newlines and nested tags."

    # missing '/'
    completion = f"<{tag}>{content}<{tag}>"
    parsed_content = parse_completion_tag(completion, tag)
    assert len(parsed_content) == 0

    completion = f"<{tag}>{content}</bad_tag>"
    parsed_content = parse_completion_tag(completion, tag)
    assert len(parsed_content) == 0

    # missing initial tag label
    completion = f"<>{content}</{tag}>"
    parsed_content = parse_completion_tag(completion, tag)
    assert len(parsed_content) == 0

    # wrong slash direction
    completion = f"<>{content}<\\{tag}>"
    parsed_content = parse_completion_tag(completion, tag)
    assert len(parsed_content) == 0


def test_parse_completion_tag_multiple():
    tag = "test_tag"
    content = "I'm <x>some text\nwith</x> newlines and nested tags."

    completion = f"<{tag}>{content}</{tag}>\nmore content<{tag}>{content}</{tag}> Yet more content."
    parsed_content = parse_completion_tag(completion, tag)
    assert len(parsed_content) == 2
    assert parsed_content[0] == content
    assert parsed_content[1] == content

    # Test multiple empty contents
    completion = f"<{tag}></{tag}>\nmore content<{tag}></{tag}> Yet more content."
    parsed_content = parse_completion_tag(completion, tag)
    assert len(parsed_content) == 2
    assert parsed_content[0] == ""
    assert parsed_content[1] == ""

    # Test content then empty content
    completion = (
        f"<{tag}>{content}</{tag}>\nmore content<{tag}></{tag}> Yet more content."
    )
    parsed_content = parse_completion_tag(completion, tag)
    assert len(parsed_content) == 2
    assert parsed_content[0] == content
    assert parsed_content[1] == ""

    # Test empty content then content
    completion = (
        f"<{tag}></{tag}>\nmore content<{tag}>{content}</{tag}> Yet more content."
    )
    parsed_content = parse_completion_tag(completion, tag)
    assert len(parsed_content) == 2
    assert parsed_content[0] == ""
    assert parsed_content[1] == content
