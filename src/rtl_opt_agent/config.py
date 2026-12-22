"""Cross-platform configuration & EDA tool path resolution."""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from typing import Dict


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _load_kv_file(path: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if not path or not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def to_yosys_path(path: str) -> str:
    """Normalize filesystem path for Yosys CLI scripts on Windows & Linux."""
    return os.path.abspath(path).replace("\\", "/")


@dataclass
class AppConfig:
    # LLM settings
    llm_base_url: str
    llm_api_key: str
    llm_model_fast: str
    llm_model_strong: str
    llm_timeout: int

    # EDA tool settings
    yosys_bin: str
    iverilog_bin: str
    vvp_bin: str
    lib_file: str

    def subprocess_env(self) -> Dict[str, str]:
        """Build subprocess environment with OSS CAD Suite bin/lib on PATH."""
        env = os.environ.copy()
        for key in ("LLM_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY"):
            env.pop(key, None)
        extra_dirs = []
        for tool in (self.yosys_bin, self.iverilog_bin, self.vvp_bin):
            if tool and os.path.isfile(tool):
                d = os.path.dirname(os.path.abspath(tool))
                if d not in extra_dirs:
                    extra_dirs.append(d)
                sib_lib = os.path.join(os.path.dirname(d), "lib")
                if os.path.isdir(sib_lib) and sib_lib not in extra_dirs:
                    extra_dirs.append(sib_lib)
        if extra_dirs:
            env["PATH"] = os.pathsep.join(extra_dirs) + os.pathsep + env.get("PATH", "")
        return env


def _resolve_tool(key: str, tools_kv: Dict[str, str], fallbacks: list[str]) -> str:
    val = tools_kv.get(key) or os.environ.get(key, "")
    if val and os.path.isfile(val):
        return os.path.abspath(val)
    for fb in fallbacks:
        if os.path.isfile(fb):
            return os.path.abspath(fb)
        found = shutil.which(fb)
        if found:
            return os.path.abspath(found)
    return val


def load_config(
    env_file: str | None = None,
    tools_env_file: str | None = None,
) -> AppConfig:
    env_path = env_file or os.path.join(PROJECT_ROOT, ".env")
    tools_path = tools_env_file or os.path.join(PROJECT_ROOT, "tools.env")
    env_kv = _load_kv_file(env_path)
    tools_kv = _load_kv_file(tools_path)

    def eget(k: str, default: str = "") -> str:
        return env_kv.get(k) or os.environ.get(k) or default

    oss_bin = os.path.join(PROJECT_ROOT, "edatools", "oss-cad-suite", "bin")
    yosys_bin = _resolve_tool(
        "YOSYS_BIN",
        tools_kv,
        [os.path.join(oss_bin, "yosys.exe"), "yosys"],
    )
    iverilog_bin = _resolve_tool(
        "IVERILOG_BIN",
        tools_kv,
        [os.path.join(oss_bin, "iverilog.exe"), "iverilog"],
    )
    vvp_bin = _resolve_tool(
        "VVP_BIN",
        tools_kv,
        [os.path.join(oss_bin, "vvp.exe"), "vvp"],
    )
    lib_file = _resolve_tool(
        "LIB_FILE",
        tools_kv,
        [
            os.path.join(PROJECT_ROOT, "edatools", "NangateOpenCellLibrary_typical.lib"),
            os.path.expanduser("~/edatools/NangateOpenCellLibrary_typical.lib"),
        ],
    )

    return AppConfig(
        llm_base_url=eget(
            "LLM_BASE_URL",
            "https://ws-npcdja3w6uwj93rw.cn-beijing.maas.aliyuncs.com/compatible-mode/v1",
        ).rstrip("/"),
        llm_api_key=eget("LLM_API_KEY", ""),
        llm_model_fast=eget("LLM_MODEL_FAST", "deepseek-v4.1-flash"),
        llm_model_strong=eget("LLM_MODEL_STRONG", "deepseek-v4-pro"),
        llm_timeout=int(eget("LLM_TIMEOUT", "180")),
        yosys_bin=yosys_bin,
        iverilog_bin=iverilog_bin,
        vvp_bin=vvp_bin,
        lib_file=lib_file,
    )
