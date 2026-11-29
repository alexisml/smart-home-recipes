"""ltchiptool, patched for the CB3S (BK7231N, bootloader BK7231N_1_0_1) in the
Gadnic RIEGAUT6 / SH-07X irrigation controller. Tested with ltchiptool 4.15.0.

Patches, all applied by monkeypatching bk7231tools before ltchiptool's CLI runs:

1. Flash size: with P24 floating at reset this bootloader reads the flash ID as
   00 00 00 (ltchiptool issue #29), so ltchiptool computes a 1-byte flash and
   refuses to work. Force 2 MiB when the ID is nonsense, and reuse a good ID
   read earlier in the session if a later read returns 00 00 00.
2. Small write packets: the 4 KiB write packet made this bootloader go silent.
   Each sector is written as 64-byte packets 15 ms apart instead, then CRC-checked.
   LT_CHUNK=<n> sets the packet size (divides 4096, max 255; 0 = stock 4 KiB),
   LT_CHUNK_DELAY_MS=<ms> the pause.
3. Resume: sectors whose flash content already matches are skipped (CRC compare),
   so re-running the same write after a dropout keeps the progress.
   LT_SKIP_SAME=0 disables it.
4. Unknown flash ID: bk7231tools' unprotect step needs a known ID and aborts on
   00 00 00. Instead, read status register 1: if no block-protect bits are set,
   skip unprotect; if some are, abort without writing the register; if it can't
   be read, carry on and rely on the per-sector CRC check.

Usage: same arguments as ltchiptool, run with the Python that has ltchiptool:
  python ltchiptool-2m.py flash read bk7231n dump.bin -d PORT -s 0 -l 0x200000 -t 300
  python ltchiptool-2m.py -v flash write firmware.uf2 -d PORT -t 300

License: MIT, like the rest of smart-home-recipes.
"""
import sys

from bk7231tools.serial.cmd_ll_flash import BK7231SerialCmdLLFlash

_orig_flash_read_id = BK7231SerialCmdLLFlash.flash_read_id


def _flash_read_id(self, cmd: int = 0x9F) -> dict:
    params = _orig_flash_read_id(self, cmd)
    print(f"W: flash ID read: {params['id'].hex(' ')} (size code {params['size_code']})", file=sys.stderr)
    # With P24 low at reset the ID reads EB 60 15. If P24 is released after
    # the link, a later read (flash_unprotect) may return 00 00 00: reuse the
    # good ID from earlier in this session instead of failing.
    good = getattr(self, "_good_flash_id", None)
    if params["id"] == b"\x00\x00\x00" and good:
        print(f"W: flash ID 000000 now; reusing {good['id'].hex(' ')} from the link", file=sys.stderr)
        self.flash_params = good
        return good
    if params["id"] != b"\x00\x00\x00":
        self._good_flash_id = params
    if params["size"] < 0x100000:
        print(
            f"W: flash ID {params['id'].hex()} gives size {params['size']} B; "
            "forcing 2 MiB (CB3S)",
            file=sys.stderr,
        )
        params["size"] = 0x200000
        self.flash_params = params
    return params


BK7231SerialCmdLLFlash.flash_read_id = _flash_read_id


# Without P24 low at reset this bootloader reads the flash ID as 00 00 00, and
# bk7231tools' flash_unprotect then aborts ("Flash ID not known") before any
# write. Unprotect only clears the block-protect bits, so instead: read status
# register 1 and continue if BP0-BP4 are already clear (they read 0x00 on this
# board). If they are set, abort without touching the register. If it can't
# even be read, continue anyway: every sector is CRC-checked after writing, so
# a protected flash shows up as a failed write, not as bad data.
# Not exercised on hardware yet: the one write without P24 read the ID fine.
from bk7231tools.serial.cmd_hl_flash import BK7231SerialCmdHLFlash  # noqa: E402

_orig_unprotect = BK7231SerialCmdHLFlash.flash_unprotect


def _flash_unprotect(self, mask: int = 0b0100000001111100) -> None:
    try:
        return _orig_unprotect(self, mask)
    except ValueError as e:
        if "Flash ID not known" not in str(e):
            raise
    try:
        sr1 = self.flash_read_sr(size=1)
    except Exception as e:  # noqa: BLE001
        print(f"W: unknown flash ID, status register unreadable ({e}); "
              "skipping unprotect, relying on per-sector CRC", file=sys.stderr)
        return
    if sr1 & 0x7C:
        raise ValueError(
            f"Unknown flash ID and block-protect bits are set (SR1=0x{sr1:02X}); "
            "not writing the status register blind. Retry with P24 low at reset."
        )
    print(f"W: unknown flash ID, SR1=0x{sr1:02X} (not protected); skipping unprotect",
          file=sys.stderr)


BK7231SerialCmdHLFlash.flash_unprotect = _flash_unprotect


# Write each 4 KiB sector as 32 x 128-byte BkFlashWriteCmnd packets instead of
# one BkFlashWrite4KCmnd. On this board (bootloader BK7231N_1_0_1, P24 held low)
# the first 4 KiB packet after a good erase got "No response received" and the
# chip went silent, while 256-byte packets were answered. 128 (not 256) because
# BkFlashWriteResp's 'written' field is one byte: 256 reports as 0.
# LT_CHUNK=0 restores the stock 4 KiB write; LT_CHUNK=<n> sets the chunk size.
import os  # noqa: E402

_ll_erase_block = BK7231SerialCmdLLFlash.flash_erase_block
# 64 by default since 2026-11-28 evening: the 2026.10.2 image's only multi-sector
# run used 64 B chunks; 128 B kept dying on the first write packet.
# LT_CHUNK_DELAY_MS pauses between chunk packets (power/timing slack).
_CHUNK = int(os.environ.get("LT_CHUNK", "64"))
_DELAY = int(os.environ.get("LT_CHUNK_DELAY_MS", "15")) / 1000
if _CHUNK:
    if not 1 <= _CHUNK <= 255 or 4096 % _CHUNK:
        raise SystemExit(f"LT_CHUNK must divide 4096 and be 1..255, got {_CHUNK}")

    def _flash_write_4k(self, start, data, crc_check=True, dry_run=False):
        if start & 0xFFF:
            raise ValueError(f"Start address (0x{start:06X}) is not 4k-aligned")
        if len(data) > 4096:
            raise ValueError(f"Data too long ({len(data)} > 4096)")
        if len(data) < 4096:
            data += (4096 - len(data)) * b"\xff"
        if dry_run:
            self.info(f" -> would write {len(data)} bytes to 0x{start:X}")
            return
        attempt = 0
        while True:
            try:
                for off in range(0, 4096, _CHUNK):
                    try:
                        self.flash_write_bytes(start + off, data[off:off + _CHUNK])
                    except ValueError:
                        print(f"W: chunk write died @ 0x{start + off:X} "
                              f"(chunk {off // _CHUNK} of {4096 // _CHUNK})", file=sys.stderr)
                        raise
                    if _DELAY:
                        import time
                        time.sleep(_DELAY)
                if crc_check:
                    self.check_crc(start, data)
                break
            except ValueError as e:
                self.warn(
                    f"Writing 4k ({_CHUNK} B chunks) failure @ {hex(start)} ({e}), "
                    f"retrying (attempt {attempt})"
                )
                attempt += 1
                if attempt > self.write_retries:
                    raise
                from bk7231tools.serial.base import EraseSize
                # the unpatched erase: a retry must really erase, never defer
                _ll_erase_block(self, start, EraseSize.SECTOR_4K, dry_run=dry_run)

    BK7231SerialCmdLLFlash.flash_write_4k = _flash_write_4k
    print(f"W: writing in {_CHUNK}-byte chunks, {int(_DELAY * 1000)} ms apart "
          "(LT_CHUNK=0 for stock 4 KiB)", file=sys.stderr)


# Skip 4 KiB sectors whose flash content already matches, so re-running the
# same write after a dropout keeps the progress instead of starting over.
# bk7231tools erases each sector, then calls flash_write_4k (or nothing, for an
# all-FF block). Here the erase is deferred: flash_write_4k compares the chip's
# CRC for the sector with the data's and skips both erase and write when equal.
# A deferred erase with no write for the same sector (empty block) is done on
# the next erase call or at the end of the write. LT_SKIP_SAME=0 disables this.
if os.environ.get("LT_SKIP_SAME", "1") != "0":
    from binascii import crc32  # noqa: E402

    from bk7231tools.serial.base import EraseSize  # noqa: E402
    from bk7231tools.serial.cmd_hl_flash import BK7231SerialCmdHLFlash  # noqa: E402

    _orig_erase = _ll_erase_block
    _inner_write_4k = BK7231SerialCmdLLFlash.flash_write_4k
    _FF_CRC = crc32(b"\xff" * 4096)

    def _flush_pending(self):
        addr = getattr(self, "_pending_erase", None)
        if addr is not None:
            self._pending_erase = None
            if self.read_flash_range_crc(addr, addr + 4096) != _FF_CRC:
                _orig_erase(self, addr, EraseSize.SECTOR_4K)

    def _erase_block(self, start, size, dry_run=False):
        if (size != EraseSize.SECTOR_4K or dry_run or start & 0xFFF
                or not getattr(self, "_defer_ok", False)):
            return _orig_erase(self, start, size, dry_run=dry_run)
        _flush_pending(self)
        self._pending_erase = start

    def _write_4k_skip(self, start, data, crc_check=True, dry_run=False):
        padded = data + (4096 - len(data)) * b"\xff"
        if not dry_run and getattr(self, "_pending_erase", None) == start:
            self._pending_erase = None
            if self.read_flash_range_crc(start, start + 4096) == crc32(padded):
                self.info(f" - already written @ 0x{start:X}, skipped")
                return
            _orig_erase(self, start, EraseSize.SECTOR_4K)
        return _inner_write_4k(self, start, data, crc_check=crc_check, dry_run=dry_run)

    _orig_flash_write_bytes_hl = BK7231SerialCmdHLFlash.program_flash

    def _program_flash(self, io, io_size, start, *args, **kwargs):
        # Only defer for sector-aligned writes: the unaligned path (the RBL
        # header at 0x129F0A) erases and then uses flash_write_bytes, which
        # this skip logic doesn't cover, so it must erase for real.
        self._defer_ok = not (start & 0xFFF)
        self._pending_erase = None
        try:
            yield from _orig_flash_write_bytes_hl(self, io, io_size, start, *args, **kwargs)
            _flush_pending(self)
        finally:
            self._defer_ok = False

    BK7231SerialCmdLLFlash.flash_erase_block = _erase_block
    BK7231SerialCmdLLFlash.flash_write_4k = _write_4k_skip
    BK7231SerialCmdHLFlash.program_flash = _program_flash
    print("W: skipping sectors that already match (LT_SKIP_SAME=0 to disable)", file=sys.stderr)

from ltchiptool import cli  # noqa: E402

sys.exit(cli())
