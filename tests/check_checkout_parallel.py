"""Verify aggregate checkout reads overlap and never clone from workers."""
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import Barrier, current_thread, main_thread
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import stack
from hub import checkouts
from owner_fixtures import init_owner

with tempfile.TemporaryDirectory() as temporary:
    projects = Path(temporary)
    rows = [dict(name=name, source=f'https://github.com/example/{name}', kind='public',
                 installer='install.sh', branch='master') for name in ('second', 'missing', 'first')]
    existing = rows[::2]
    for row in existing:
        path = projects / row['name']
        init_owner(path, row['source'])
        (path / 'install.sh').touch()

    gate = Barrier(2, timeout=5)
    original = checkouts.require_checkout

    def validate(checkout, row):
        """Require two simultaneous existing checkout validations.
        Parameters: checkout - owner path; row - registry record.
        Returns: the validated path.
        """
        print(f'checkout={checkout} row={row}', file=sys.stderr)
        gate.wait()
        result = original(checkout, row)
        print(result, file=sys.stderr)
        return result

    def preview(*args, **kwargs):
        """Check that missing owner handling stays on the calling thread.
        Parameters: args - positional checkout inputs; kwargs - named checkout inputs.
        Returns: the previewed owner path.
        """
        print(f'args={args} kwargs={kwargs}', file=sys.stderr)
        assert current_thread() is main_thread()
        result = checkouts.ensure_checkout(*args, **kwargs)
        print(result, file=sys.stderr)
        return result

    with patch.object(checkouts, 'require_checkout', validate), patch.object(stack, 'ensure_checkout', preview) as ensure:
        result = stack.aggregate_checkouts(rows, projects, False, True)
        assert result == [(row, projects / row['name']) for row in rows], result
        assert not (projects / 'missing').exists()

    (projects / 'first/install.sh').unlink()
    try:
        stack.aggregate_checkouts(existing, projects, True, False)
    except ValueError as error:
        assert 'first' in str(error) and 'install.sh' in str(error), error
    else:
        raise AssertionError('missing installer accepted')

    with patch('concurrent.futures.ThreadPoolExecutor.submit', side_effect=KeyboardInterrupt), \
            patch('concurrent.futures.ThreadPoolExecutor.shutdown') as shutdown:
        try:
            stack.aggregate_checkouts(existing, projects, True, False)
        except KeyboardInterrupt:
            shutdown.assert_called_once_with(cancel_futures=True)
        else:
            raise AssertionError('cancelled validation continued')

    with patch.object(subprocess, 'check_output', side_effect=subprocess.TimeoutExpired('git', 30)) as git:
        try:
            stack.aggregate_checkouts(existing, projects, True, False)
        except ValueError as error:
            assert 'timed out' in str(error), error
            assert git.call_args.kwargs['timeout'] == 30
        else:
            raise AssertionError('Git timeout ignored')
