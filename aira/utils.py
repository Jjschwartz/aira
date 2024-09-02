import re


def parse_completion_tag(completion: str, tag: str) -> list[str]:
    """Parse text between <tag></tag> tags in completion.

    Returns None if unable to parse.
    """
    # ref: https://stackoverflow.com/questions/45527889/how-do-i-use-f-string-with-regex-in-python
    regex_pattern = rf"(?<=<{tag}>)(.*?)(?:</{tag}>)"
    # DOTALL flag makes '.' regex also match new lines
    matches = re.findall(regex_pattern, completion, flags=re.DOTALL)
    return matches
