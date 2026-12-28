import os
import re
from datetime import date, datetime

import jinja2

# variables that should be always available in a template
BASIC_VARS = {
    "env": os.environ,
    "now": datetime.now,
    "utcnow": datetime.utcnow,
    "today": date.today,
}


def finalize_placeholder(x):
    # This is used to make the `path` arg available in the filters and actions.
    # If a template uses `path` where no syspath is available this makes it possible
    # to raise an exception.
    if isinstance(x, Exception):
        raise x
    return x


Template = jinja2.Environment(
    variable_start_string="{",
    variable_end_string="}",
    autoescape=False,
    finalize=finalize_placeholder,
    undefined=jinja2.StrictUndefined,
)


@jinja2.pass_context
def _collect_value(context, x):
    values = context["_shell_values"]
    values.append(str(finalize_placeholder(x)))
    return f"\0{len(values) - 1}\0"


ShellTemplate = Template.overlay(finalize=_collect_value)

# an escaped character, a quote, or a placeholder marker
_SHELL_TOKEN = re.compile(r"\\.|['\"]|\0(\d+)\0", re.DOTALL)


def render_shell(template: str, args=None) -> tuple[str, dict[str, str]]:
    """
    Render a POSIX shell command without putting any placeholder value into the
    command text. Each value is returned as an environment variable and the command
    only refers to it, so file names cannot be run by the shell.
    """
    values: list[str] = []
    text = render(
        ShellTemplate.from_string(template),
        {**(args or {}), "_shell_values": values},
    )
    quote = ""

    def reference(match: re.Match) -> str:
        nonlocal quote
        token = match[0]
        if match[1] is None:
            if token in ("'", '"') and quote in ("", token):
                quote = "" if quote else token
            # a backslash does not escape the closing quote of a single quoted string
            elif quote == "'" and token == "\\'":
                quote = ""
            return token
        name = f"ORGANIZE_VALUE_{match[1]}"
        if quote == '"':
            return f"${{{name}}}"
        if quote == "'":
            return f"'\"${name}\"'"
        return f'"${name}"'

    command = _SHELL_TOKEN.sub(reference, text)
    return command, {f"ORGANIZE_VALUE_{i}": value for i, value in enumerate(values)}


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
