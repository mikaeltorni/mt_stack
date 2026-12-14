"""Verify the installed Code Mode host over its gRPC stdio transport."""
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile

assert os.environ.get('MT_STACK_VM_TEST') == '1', 'Run only inside the disposable test VM'
import grpc
from grpc_tools import protoc

projects = Path(os.environ.get('MT_STACK_PROJECTS_DIR', Path.home() / 'projects'))
schema = projects / 'codex/codex-rs/code-mode-protocol/src/grpc/codex.code_mode.v1.proto'
host = Path.home() / '.local/bin/codex-code-mode-host'
with tempfile.TemporaryDirectory() as directory:
    # Generate a client for the exact fork under test, outside the checkout.
    proto = Path(directory) / 'code_mode.proto'
    shutil.copyfile(schema, proto)
    assert protoc.main(['protoc', '-I' + directory, '--python_out=' + directory,
                        '--grpc_python_out=' + directory, str(proto)]) == 0
    sys.path.insert(0, directory)
    import code_mode_pb2 as api
    from code_mode_pb2_grpc import CodeModeHostStub

    # Give the stdio process the connected end of a private local socket.
    address = directory + '/host.sock'
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(address)
        listener.listen(1)
        listener.settimeout(10)
        with grpc.insecure_channel('unix:' + address, options=[('grpc.default_authority', 'localhost')]) as channel:
            ready = grpc.channel_ready_future(channel)
            connection, _ = listener.accept()
            with connection:
                process = subprocess.Popen([host, '--listen', 'stdio'], stdin=connection,
                                           stdout=connection)
            try:
                ready.result(timeout=10)
                client = CodeModeHostStub(channel)
                lease = client.OpenSession(api.OpenSessionRequest(), timeout=30)
                session = next(lease).opened.session_id
                assert session
                request = api.ExecuteRequest(session_id=session, execution_id='vm-exec',
                                             tool_call_id='vm-arithmetic', source='text(6 * 7)',
                                             yield_time_ms=10000, max_output_tokens=100)
                started, ended = client.Execute(request, timeout=20)
                assert started.started.execution_id == request.execution_id, started
                outcome = ended.outcome
                assert outcome.cell_id == started.started.cell_id, outcome
                assert outcome.HasField('completed') and not outcome.completed.HasField('error_text'), outcome
                assert [item.text.text for item in outcome.content_items] == ['42'], outcome
                client.CloseSession(api.CloseSessionRequest(session_id=session), timeout=5)
                lease.cancel()
                channel.close()
                assert process.wait(timeout=10) == 0
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=10)
print('PASS: installed Code Mode host opens, evaluates 6*7=42 and closes a session')
