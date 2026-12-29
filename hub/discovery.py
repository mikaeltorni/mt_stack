"""Collect independent, read-only owner metadata in registry order."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import sys

from hub import diagnostics
from hub.owners import read_components, read_owner_snapshot, read_owner_states

MAX_OWNER_READERS = 4


def read_metadata(row, checkout, mode):
    """Load one owner's metadata without changing any checkout or menu state.
    Parameters: row - registry owner; checkout - prepared path; mode - menu, detect or export.
    Returns: component records and any separately requested detection states.
    """
    if diagnostics.verbose:
        print(f'row={row["name"]!r} checkout={checkout!r} mode={mode!r}', file=sys.stderr)
    states = {}
    if mode == 'menu':
        records = read_owner_snapshot(checkout, row) if row.get('kind') != 'metadata' and (checkout / row['installer']).is_file() else []
    else:
        records = read_components(checkout, row)
        if mode == 'detect':
            states = read_owner_states(checkout, row, records)
    result = records, states
    if diagnostics.verbose:
        print(f"records={len(records)} states={len(states)}", file=sys.stderr)
    return result


def discover_owners(checkouts, mode):
    """Collect owner results by name and return them in checkout order.
    Parameters: checkouts - ordered registry row and checkout pairs; mode - menu, detect or export.
    Returns: ordered owner, checkout, component and state tuples after all reads succeed.
    """
    if diagnostics.verbose:
        print(f'checkouts={len(checkouts)} mode={mode!r}', file=sys.stderr)
    results, errors = {}, {}
    if checkouts:
        pool = ThreadPoolExecutor(max_workers=min(MAX_OWNER_READERS, len(checkouts)))
        try:
            jobs = {pool.submit(read_metadata, row, path, mode): row['name'] for row, path in checkouts}
            for job in as_completed(jobs):
                name = jobs[job]
                try:
                    results[name] = job.result()
                except Exception as error:
                    errors[name] = str(error)
                if diagnostics.verbose:
                    print(f'{name} {mode}: {errors.get(name, "complete")}', file=sys.stderr)
        finally:
            pool.shutdown(cancel_futures=True)
    if errors:
        raise ValueError('\n'.join(f'{name}: {errors[name]}' for name in sorted(errors)))
    result = [(row, path, *results[row['name']]) for row, path in checkouts]
    if diagnostics.verbose:
        print(f"owners={len(result)}", file=sys.stderr)
    return result
