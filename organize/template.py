import os
from datetime import date, datetime
from pathlib import Path

import jinja2
from jinja2.sandbox import SandboxedEnvironment

# variables that should be always available in a template
BASIC_VARS = {
    "env": os.environ,
    "now": datetime.now,
    "utcnow": datetime.utcnow,
    "today": date.today,
}

# Mutating pathlib.Path methods must not run during template rendering
# (including `organize sim`).
_UNSAFE_PATH_METHODS = frozenset(
    {
        "chmod",
        "hardlink_to",
        "lchmod",
        "link_to",
        "mkdir",
        "open",
        "rename",
        "replace",
        "rmdir",
        "symlink_to",
        "touch",
        "unlink",
        "write_bytes",
        "write_text",
    }
)


def finalize_placeholder(x):
    # This is used to make the `path` arg available in the filters and actions.
    # If a template uses `path` where no syspath is available this makes it possible
    # to raise an exception.
    if isinstance(x, Exception):
        raise x
    return x


class _OrganizeEnvironment(SandboxedEnvironment):
    def is_safe_callable(self, obj):
        owner = getattr(obj, "__self__", None)
        name = getattr(obj, "__name__", None)
        if isinstance(owner, Path) and name in _UNSAFE_PATH_METHODS:
            return False
        return super().is_safe_callable(obj)


Template = _OrganizeEnvironment(
    variable_start_string="{",
    variable_end_string="}",
    autoescape=False,
    finalize=finalize_placeholder,
    undefined=jinja2.StrictUndefined,
)


def render(template: str | jinja2.Template, args=None) -> str:
    if args is None:
        args = {}
    try:
        if isinstance(template, jinja2.Template):
            text = template.render(**args, **BASIC_VARS)
        else:
            text = Template.from_string(template).render(**args, **BASIC_VARS)
    except jinja2.UndefinedError as e:
        msg = f"Missing value for template: {e}. Maybe you forgot a filter?"
        raise ValueError(msg) from e

    # expand user and fill environment vars
    text = os.path.expanduser(text)
    text = os.path.expandvars(text)
    return text
