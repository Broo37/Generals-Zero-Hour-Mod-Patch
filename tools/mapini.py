"""Combine Chaos's map.ini with our additions."""


def merge_map_ini(chaos_ini, additions):
    """Return Chaos's exact bytes, a blank line, then our additions with CRLF line endings."""
    crlf = additions.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    return chaos_ini + b"\r\n\r\n" + crlf
