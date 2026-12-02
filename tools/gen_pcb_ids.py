# SPDX-FileCopyrightText: 2026 msyrt-sys
# SPDX-License-Identifier: MIT
"""Şema ve PCB arasında ortak (deterministik) UUID'ler."""
import uuid
NS = uuid.UUID("6b1f3c1e-6f0e-4a55-9a51-10c0ffee0001")


def sym_uuid(ref):
    return str(uuid.uuid5(NS, "sym:" + ref))


def sheet_uuid(sheet):
    return str(uuid.uuid5(NS, "sheet:" + sheet))
