import os
import subprocess
from typing import ClassVar

from pydantic.config import ConfigDict
from pydantic.dataclasses import dataclass

from organize.action import ActionConfig
from organize.output import Output
from organize.resource import Resource
from organize.template import Template, render, render_shell

# TODO: Terminal waterfall: https://github.com/Textualize/rich/discussions/2985


@dataclass(config=ConfigDict(coerce_numbers_to_str=True, extra="forbid"))
class Shell:
    """
    Executes a shell command

    On Linux and macOS, placeholder values such as `{path}` are passed to the shell as
    literal text, so a file name cannot run commands. Don't pass them on to something
    that runs its argument as code, like `bash -c` or `eval`.

    Attributes:
        cmd (str): The command to execute.
        run_in_simulation (bool):
            Whether to execute in simulation mode (default = false)
        ignore_errors (bool):
            Whether to continue on returncodes != 0.
        simulation_output (str):
            The value of `{shell.output}` if run in simulation
        simulation_returncode (int):
            The value of `{shell.returncode}` if run in simulation

    Returns

    - `{shell.output}` (`str`): The stdout of the executed process.
    - `{shell.returncode}` (`int`): The returncode of the executed process.
    """

    cmd: str
    run_in_simulation: bool = False
    ignore_errors: bool = False
    simulation_output: str = "** simulation **"
    simulation_returncode: int = 0

    action_config: ClassVar[ActionConfig] = ActionConfig(
        name="shell",
        standalone=True,
        files=True,
        dirs=True,
    )

    def __post_init__(self):
        self._cmd = Template.from_string(self.cmd)
        self._simulation_output = Template.from_string(self.simulation_output)

    def pipeline(self, res: Resource, output: Output, simulate: bool):
        full_cmd = render(self._cmd, res.dict())

        if not simulate or self.run_in_simulation:
            output.msg(res=res, msg=f"$ {full_cmd}", sender=self)
            command, env = full_cmd, None
            if os.name == "posix":
                command, values = render_shell(self.cmd, res.dict())
                env = {**os.environ, **values}
            try:
                call = subprocess.run(
                    command,
                    env=env,
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    shell=True,
                )
                res.vars[self.action_config.name] = {
                    "output": call.stdout.decode("utf-8"),
                    "returncode": call.returncode,
                }
            except subprocess.CalledProcessError as e:
                if not self.ignore_errors:
                    raise
                output.msg(
                    res=res,
                    msg=f"Ignoring error: {e}",
                    sender=self,
                    level="warn",
                )
                res.vars[self.action_config.name] = {
                    "output": e.output.decode("utf-8"),
                    "returncode": e.returncode,
                }

        else:
            output.msg(
                res=res,
                msg=f"** not run in simulation ** $ {full_cmd}",
                sender=self,
            )
            res.vars[self.action_config.name] = {
                "output": render(self._simulation_output, res.dict()),
                "returncode": self.simulation_returncode,
            }
