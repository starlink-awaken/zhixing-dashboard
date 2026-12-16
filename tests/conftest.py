"""让 tests/ 下的用例能导入仓库顶层的扁平模块（live_server/auto_healer 等）。"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
