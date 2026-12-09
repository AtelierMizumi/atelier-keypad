# Rev 2.0 Real Build: Repo Track Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the repo ready for the owner to order and hand-build rev 2.0: a CBT7 firmware build as a second way past G1, a `gerbers.zip` the PCB shops take, and a build log that walks the gated orders.

**Architecture:** The CBT7 build reuses `firmware/he/build.sh` and patches only the copied libhmk tree in `build/fw/src`, never the submodule. A small Python helper does the patch, so it can be tested. `scripts/fab.sh` adds one zip step. The build log is a Markdown checklist that links to the existing bring-up tables instead of copying them.

**Tech Stack:** bash, Python 3 (uv, pytest, pyelftools), libhmk v1.8.1 (PlatformIO), KiCad 10 in Docker.

**Spec:** `docs/superpowers/specs/2026-11-16-rev2-real-build.md`

## Global Constraints

- The default build stays the CCT7: `firmware/he/build.sh` with no arguments still writes `build/fw/atelier-he.bin`, byte for byte as before.
- Never edit `firmware/he/libhmk/` (a pinned submodule, v1.8.1). Patch only the copy in `build/fw/src`.
- No `*.zip` is committed. `build/` is already ignored.
- The routed board is not touched. Any change to `hardware/he/*.kicad_*` is out of scope (that would be rev 2.1).
- Commit after each task with a Conventional Commit message. No push, no tag.
- Docs are in English, matching the existing `docs/`.

## Review Focus

1. A libhmk bump moves or renames `num_sectors=128` in `drivers.py`. The CBT7 patch must fail loudly, never build a 256 KB image silently. Task 1, `test_missing_anchor_raises`.
2. The CBT7 image's wear-leveling store ends past 128 KB, so settings writes would fault on the real chip. Task 1, `test_cbt7_elf_fits_128k`.
3. Running `build.sh --chip cbt7` then `build.sh` gives a CCT7 binary that still carries the CBT7 patch. Each run starts from a fresh `git archive` copy. Task 1, step 6.
4. `gerbers.zip` goes stale or nests a folder (`gerbers/F_Cu.gbr`). Shops reject nested zips. Task 2, `test_gerbers_zip_is_flat_copy_of_gerber_folder`.
5. The owner flashes the CCT7 binary onto a CBT7 chip. The build log's step 3 names which `.bin` goes with which chip. Task 3, verification grep.

---

### Task 1: CBT7 firmware variant

**Files:**
- Create: `firmware/he/variant.py`
- Create: `firmware/he/tests/test_variant.py`
- Modify: `firmware/he/build.sh` (argument parsing, the patch call, output names)
- Modify: `.github/workflows/ci.yml:45` (also build the CBT7 image, then run its ELF test with `FW_REQUIRED=1`)
- Modify: `firmware/he/README.md` (one paragraph: when to use `--chip cbt7`)

**Interfaces:**
- Produces: `variant.CHIPS: dict[str, int]`, which is `{"cct7": 128, "cbt7": 64}` (2 KB sectors, so 256 KB and 128 KB).
- Produces: `variant.patch_drivers(text: str, chip: str) -> str`. It returns `drivers.py` text with the `AT32F405XX` block's `num_sectors` set to `CHIPS[chip]`. For `"cct7"` the text comes back unchanged. It raises `ValueError` when the chip is unknown, or when `num_sectors=128` does not appear exactly once inside the `AT32F405XX = Driver(` block.
- Produces: CLI `python3 variant.py <src_dir> <chip>`, which rewrites `<src_dir>/scripts/drivers.py` in place.
- Produces: `build.sh [--chip cct7|cbt7]`. With `cct7`, the default, it writes `build/fw/atelier-he.bin`. With `cbt7` it writes `build/fw/atelier-he-cbt7.bin` and `build/fw/atelier-he-cbt7.elf`.

- [ ] **Step 1: Check the CBT7's RAM in the AT32F405 datasheet**

  The linker script hard-codes `RAM 102K` (`libhmk/linker/at32f405xc.ld:39`). Confirm that the AT32F405CBT7 has 102 KB of SRAM, as the CCT7 does. If it has less, stop and report: the variant would also need a linker change, and the spec did not cover that.

- [ ] **Step 2: Write the failing tests** in `firmware/he/tests/test_variant.py`

  ```python
  DRIVERS = Path(__file__).resolve().parents[1] / "libhmk" / "scripts" / "drivers.py"
  ELF = ROOT / "build" / "fw" / "atelier-he-cbt7.elf"   # ROOT = repo root, parents[3]
  needs_elf = pytest.mark.skipif(not ELF.exists() and os.environ.get("FW_REQUIRED") != "1", reason="build.sh --chip cbt7 not run")

  def at32_block(text): return text[text.index("AT32F405XX = Driver("):]  # up to the next top-level "\n)\n"

  def test_cct7_leaves_drivers_unchanged():
      t = DRIVERS.read_text(); assert variant.patch_drivers(t, "cct7") == t

  def test_cbt7_halves_only_the_at32f405_flash():
      t = DRIVERS.read_text(); p = variant.patch_drivers(t, "cbt7")
      assert "num_sectors=64" in at32_block(p) and "num_sectors=128" not in at32_block(p)
      assert p.replace("num_sectors=64", "num_sectors=128", 1) == t

  def test_unknown_chip_raises():
      with pytest.raises(ValueError): variant.patch_drivers(DRIVERS.read_text(), "rct7")

  def test_missing_anchor_raises():
      with pytest.raises(ValueError): variant.patch_drivers("AT32F405XX = Driver(\n)\n", "cbt7")

  @needs_elf
  def test_cbt7_elf_fits_128k():
      # pyelftools: absolute symbols FLASH_SIZE and WL_BASE_ADDRESS come from --defsym (make.py:46,132)
      sym = elf_symbols(ELF)
      assert sym["FLASH_SIZE"] == 128 * 1024
      assert sym["WL_BASE_ADDRESS"] + 8192 + 65536 <= 128 * 1024        # WL virtual + write log (make.py defaults)
      assert (ELF.with_suffix(".bin")).stat().st_size <= sym["WL_BASE_ADDRESS"]
  ```

  `elf_symbols(path) -> dict[str, int]` is a small helper in the same file that reads `.symtab` with pyelftools.

- [ ] **Step 3: Run it and confirm it fails for the right reason**

  Run: `cd firmware/he && uv run --no-project --with pytest --with pyelftools pytest -q tests/test_variant.py`
  Expected: collection error `ModuleNotFoundError: No module named 'variant'`. The ELF test is skipped. Add `sys.path.insert(0, <firmware/he>)` to `tests/conftest.py` if the import path is what fails, rather than the missing module.

- [ ] **Step 4: Implement `firmware/he/variant.py`**

  Slice the text from `AT32F405XX = Driver(` to the block's closing `\n)\n`. Require exactly one `num_sectors=128` in that slice, replace it there, and leave everything outside the slice untouched.

- [ ] **Step 5: Run the unit tests and confirm they pass**

  Same command as step 3. Expected: 4 passed, 1 skipped.

- [ ] **Step 6: Wire it into `build.sh`**

  Parse `--chip` (default `cct7`, reject any other value with exit 2). Run `python3 "$here/variant.py" "$src" "$chip"` after the `git archive` copy and the digital-keys patch, and before `setup.py`. Name the outputs as in Interfaces. The existing `rm -rf` of `$src` already gives every run a clean copy; keep it.

- [ ] **Step 7: Build both images and run the ELF test**

  Run: `firmware/he/build.sh --chip cbt7 && cd firmware/he && FW_REQUIRED=1 uv run --no-project --with pytest --with pyelftools pytest -q tests/test_variant.py`
  Expected: 5 passed.

  Then: record `sha256sum build/fw/atelier-he.bin` before step 6; after the cbt7 build above, run `firmware/he/build.sh` and compare (covers Review Focus 3).
  Expected: identical hash. The default build is unchanged and carries no leftover patch.

- [ ] **Step 8: Update CI and the README**

  In CI, after `firmware/he/build.sh`, add `firmware/he/build.sh --chip cbt7` and the `FW_REQUIRED=1` test run, and add `pyelftools` to the firmware test step's `--with` list. Put the CBT7 build after the package step, or rebuild the CCT7 afterwards, so `fab.sh` still copies the CCT7 `atelier-he.bin`.

  In the README, explain when to use the CBT7: only when the agency sells an AT32F405CBT7 and not the CCT7. Flash `atelier-he-cbt7.bin` onto it.

- [ ] **Step 9: Run all firmware tests**

  Run: `cd firmware/he && uv run --no-project --with pytest --with pyelftools pytest -q`
  Expected: all pass. The ELF test passes or skips depending on whether the image was built.

- [ ] **Step 10: Commit**

  `feat(fw): AT32F405CBT7 build variant (128 KB flash) via build.sh --chip cbt7`

### Task 2: `gerbers.zip` in the production package

**Files:**
- Modify: `scripts/fab.sh` (after the drill export)
- Modify: `hardware/he/tests/test_fab.py` (new test, using the existing `needs_pkg` marker)

**Interfaces:**
- Produces: `build/fab/<rev>/gerbers.zip` for both rev2.0 and rev1. It is flat: the member names equal the file names in `gerbers/`, with no directory prefix.

- [ ] **Step 1: Write the failing test**

  ```python
  @needs_pkg
  def test_gerbers_zip_is_flat_copy_of_gerber_folder():
      with zipfile.ZipFile(PKG / "gerbers.zip") as z:
          names = sorted(z.namelist())
          assert names == sorted(p.name for p in (PKG / "gerbers").iterdir())
          assert all(z.read(n) == (PKG / "gerbers" / n).read_bytes() for n in names)
  ```

- [ ] **Step 2: Run it and confirm it fails**

  Run: `cd hardware/he && FAB_REQUIRED=1 uv run --no-project --with pytest pytest -q tests/test_fab.py -k zip`
  Expected: FAIL with `FileNotFoundError ... gerbers.zip`. The local package from Nov 14 exists, but it has no zip.

- [ ] **Step 3: Add the zip step to `fab.sh`**

  Run `(cd "$OUT/gerbers" && python3 -m zipfile -c ../gerbers.zip ./*)` right after the drill export. That uses Python's zipfile, so no `zip` binary is needed. Check that `./*` gives member names without a `./` prefix. If it does not, list the files with `printf '%s\n' *`.

- [ ] **Step 4: Rebuild and confirm the test passes**

  Run: `scripts/he.sh && scripts/fab.sh && cd hardware/he && FAB_REQUIRED=1 uv run --no-project --with pytest pytest -q tests/test_fab.py`
  Expected: all pass. This needs Docker and the `kicad/kicad:10.0.8-full` image. If the image is not pulled, run `docker pull` once with network access.

- [ ] **Step 5: Commit**

  `feat(fab): package gerbers.zip for PCB shop upload forms`

### Task 3: Build log and doc links

**Files:**
- Create: `docs/build/rev2-build-log.md`
- Modify: `docs/build/order-plan.md` (answer the "fits in 128 KB" open question, and link the log)
- Modify: `docs/rev2-board.md` (G1 line: CBT7 is now a valid alternative)

**Interfaces:**
- Consumes: the Task 1 binary names (`atelier-he.bin` for CCT7, `atelier-he-cbt7.bin` for CBT7) and the Task 2 `gerbers.zip`.

- [ ] **Step 1: Write `docs/build/rev2-build-log.md`**

  Write one section per step of `order-plan.md` (1–6). Each section has:
  - a `- [ ]` ordered line and a `- [ ]` received line;
  - a table with Shop, Link, Price paid (VND), Ordered, Received;
  - the gate, worded as in the plan, with a Pass/Fail cell and a notes line.

  Steps 1, 3, 4 and 6 also need this:
  - **Step 1, WeAct.** Read the crystal marking. If it is 12.000, flash `firmware.bin` by DFU and check `lsusb -t` for `480M`. If it is anything else, record it: the 480M gate moves to the real PCB, and this step only proves the chip is genuine (the DFU device enumerates and reports an AT32F405). The reason is that libhmk asserts a 12 MHz crystal (`hardware/at32f405xx/at32f402_405_conf.h:25`).
  - **Step 3, agency.** Record which chip came, CCT7 or CBT7, and the matching `.bin`.
  - **Step 4, PCB.** Upload `gerbers.zip`, and keep a screenshot of the quote showing 1.2 mm before paying.
  - **Step 6, assembly.** Tick off stages A–D from `rev2-bringup.md` §1, then point to its §3–§5 tables for the numbers. Do not copy those tables.

  End with a running total line set against the budget: planned 990,500 VND, range 665,400–1,574,500.

- [ ] **Step 2: Update `order-plan.md` and `rev2-board.md`**

  In `order-plan.md`, replace the "Does the libhmk build fit in 128 KB?" open question with the answer and a link. The answer: yes, 31 KB of code. With the 72 KB settings store the image ends below 128 KB, and it is built with `build.sh --chip cbt7`. Then link the build log from the top of the sequence.

  In `rev2-board.md` G1, add that a CBT7 listing also satisfies G1.

- [ ] **Step 3: Verify the links and names**

  Run: `grep -n "atelier-he-cbt7.bin\|gerbers.zip\|480M\|rev2-bringup.md" docs/build/rev2-build-log.md && grep -n "rev2-build-log" docs/build/order-plan.md`
  Expected: every pattern matches at least once.

- [ ] **Step 4: Run the whole test suite once**

  Run the CI test lines, then confirm that `git status` shows only the intended files:
  - `cd hardware/he && uv run --no-project --with pytest pytest -q tests`
  - `cd firmware/he && uv run --no-project --with pytest --with pyelftools pytest -q`

  Expected: all pass.

- [ ] **Step 5: Commit**

  Commit the build log and the doc links together with the spec and this plan:
  `docs(build): rev 2.0 build log; CBT7 answers the 128 KB question`
