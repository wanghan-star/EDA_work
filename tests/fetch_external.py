"""Materialize the locked external evaluation set; keep upstream license headers."""
import argparse
import hashlib
from pathlib import Path
import urllib.request
from urllib.parse import quote


SOURCES = {
    "axis_frame_len": ("alexforencich/verilog-axis",
        "48ff7a7e2ef782cf778d47910cf85835c64b1bce", "49ce097a1c24903344f483075721e6c84ba905e2"),
    "axis_rate_limit": ("alexforencich/verilog-axis",
        "48ff7a7e2ef782cf778d47910cf85835c64b1bce", "e748a15c5466070b36bb4878cea483072ba73759"),
    "uart_rx": ("alexforencich/verilog-uart",
        "1b867e53af738e4a8bc7c839ca2f1c07f40382dc", "9c7985daa41c48154ab216fe839a6bba756b463f"),
    "eth_axis_rx": ("alexforencich/verilog-ethernet",
        "77320a9471d19c7dd383914bc049e02d9f4f1ffb", "bd56e28e4dbcdf14c184a3d01a21f26aba460c84"),
}


PROJECT_F = {
    "display/display_24x18": "eb0632a218511f508c8e7c0889cfb59baf0bbfd5",
    "display/tmds_encoder_dvi": "58744a86b107e80c33fd257f36ead2be7f8277f1",
    "graphics/draw_line": "5ca0cdd534150c2f18d27dbb901cb94c7d8f34db",
    "maths/sqrt_int": "c79f685d0f676a85700c037ed55cc3578a061603",
}


RTLLM = {
    "Others/calendar": "25a57565ec267bb64ef5edb0edfa7e92fb75a006",
    "Others/traffic_light": "9f50e86dee70bda220a8fe35d609d2b2c82a129d",
    "Others/pulse_detect": "12ca68b1b149bc458d1463835981d2cc1cd320b2",
    "RISC-V/instr_reg": "e413e8deca9851163a93dec4399daf1fc98f54db",
}


NEW_INPUTS = {
    "Miscellaneous/Others/parallel2serial": "40400e00878b652ca2455fcf804471bee8605179",
    "Miscellaneous/Signal generation/signal_generator": "8c748addf3c61ab76134c0b4c1030e26d343e922",
    "Miscellaneous/Frequency divider/freq_divbyeven": "0264f3d703bec904445c287108d6e979c58dab4f",
    "Control/Counter/JC_counter": "c1aea4296f53c0c26ae3d2fc397034887f8490c2",
}


GROUP_M = {
    "ptp_tag_insert": ("alexforencich/verilog-ethernet",
        "77320a9471d19c7dd383914bc049e02d9f4f1ffb", "f83c2138221d553e90facb71c46c536332079cf7"),
    "eth_phy_10g_rx_watchdog": ("alexforencich/verilog-ethernet",
        "77320a9471d19c7dd383914bc049e02d9f4f1ffb", "bbf1b6ad4efb64a0a14847923677a1f08a10d252"),
    "axis_crosspoint": ("alexforencich/verilog-axis",
        "48ff7a7e2ef782cf778d47910cf85835c64b1bce", "9b84caa2226b594785d81903724b07ebc8d8f22d"),
    "pcie_tlp_fc_count": ("alexforencich/verilog-pcie",
        "25156a9a162c41c60f11f41590c7d006d015ae5a", "565610e151395efe20f5c3908c28b1533f60aa91"),
}


def fetch(root, project_f=False, rtllm=False, group_l=False, group_m=False):
    sources = [(name, repo, rev, f"rtl/{name}.v", blob) for name, (repo, rev, blob) in (GROUP_M if group_m else SOURCES).items()]
    if project_f:
        sources = [(Path(path).name, "projf/projf-explore", "dd212c2e5e0e0d8bdcf93ba077630dbfd49ae708",
                    f"lib/{path}.sv", blob) for path, blob in PROJECT_F.items()]
    if rtllm or group_l:
        paths = NEW_INPUTS if group_l else {"Miscellaneous/"+p: b for p,b in RTLLM.items()}
        sources = [(Path(path).name, "hkust-zhiyao/RTLLM", "51ed553d0ffd32797a1a0a13e051656bf302c81f",
                    f"{path}/verified_{Path(path).name}.v", blob) for path, blob in paths.items()]
    for name, repo, rev, path, blob in sources:
        dest = root / name / "rtl.v"
        url = f"https://raw.githubusercontent.com/{repo}/{rev}/{quote(path)}"
        if dest.exists():
            data = dest.read_bytes()
        else:
            with urllib.request.urlopen(url, timeout=30) as response:
                data = response.read()
        if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != blob:
            raise ValueError(f"Unexpected contents at {dest}")
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        print(name, len(data.splitlines()), url)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--project-f", action="store_true")
    group.add_argument("--rtllm", action="store_true")
    group.add_argument("--group-l", action="store_true")
    group.add_argument("--group-m", action="store_true")
    args = parser.parse_args()
    fetch(args.directory, args.project_f, args.rtllm, args.group_l, args.group_m)
