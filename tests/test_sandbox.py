import pytest
import pandas as pd
import numpy as np
from app.sandbox import run_qa_code, SandboxExecutionError, json_safe

def test_sandbox_normal_execution():
    df = pd.DataFrame({"name": ["Alice", "Bob", "Charlie"], "marks": [85, 92, 78]})
    code = "result = df['marks'].mean()"
    res = run_qa_code(code, df)
    assert res == 85.0

def test_sandbox_dataframe_output():
    df = pd.DataFrame({"name": ["Alice", "Bob"], "marks": [85, 92]})
    code = "result = df[df['marks'] > 80]"
    res = run_qa_code(code, df)
    assert res["type"] == "dataframe"
    assert len(res["data"]) == 2

def test_sandbox_shape_capping():
    # Create large dataframe: 300 rows x 60 columns
    large_df = pd.DataFrame(np.random.randint(0, 100, size=(300, 60)))
    code = "result = df"
    res = run_qa_code(code, large_df)
    assert res["type"] == "dataframe"
    assert res["shape"] == [300, 60]
    assert len(res["data"]) == 200  # Capped at 200 rows

def test_sandbox_blocked_os_import():
    df = pd.DataFrame({"a": [1, 2, 3]})
    code = "import os; result = os.listdir('.')"
    with pytest.raises(SandboxExecutionError):
        run_qa_code(code, df)

def test_sandbox_blocked_sys_access():
    df = pd.DataFrame({"a": [1, 2, 3]})
    code = "import sys; result = sys.modules"
    with pytest.raises(SandboxExecutionError):
        run_qa_code(code, df)

def test_sandbox_blocked_file_open():
    df = pd.DataFrame({"a": [1, 2, 3]})
    code = "with open('.env', 'r') as f: result = f.read()"
    with pytest.raises(SandboxExecutionError):
        run_qa_code(code, df)

def test_sandbox_timeout():
    df = pd.DataFrame({"a": [1, 2, 3]})
    code = "x = 0\nwhile True:\n    x += 1"
    with pytest.raises(SandboxExecutionError) as exc_info:
        run_qa_code(code, df, timeout_seconds=1)
    assert "timed out" in str(exc_info.value)
