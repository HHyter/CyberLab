# Checkpoint tiếp tục M07–M10

**Checkpoint:** 2026-12-18 23:27 UTC, clean-environment backend checks, scoped guest inspection and current read-only host recheck complete
**Working branch:** `feature/m07-wazuh`
**Baseline HEAD:** `7c9dba72ba2da793c4baa58a03b7adbedb7b030d`
**State:** local changes unstaged/uncommitted; no data migration or live alert write.

Latest: the disposable backend environment passed pip check, Ruff, Mypy, external-cache compileall and the full PostgreSQL suite (144 + 13 subtests). The approved Ubuntu guest start ended at GNOME login; soft-stop succeeded. A direct VBoxManage Kali startup succeeded, ACPI did not shut it down, then savestate released resources; Kali currently reports `saved` and will resume on next start. Current read-only VBoxManage inventory/state and VMware running-list calls exit 0; both running lists are empty and free RAM is 7.18 GiB. PostgreSQL is loopback-only and Running; VBoxSDS was observed Stopped then Running (Manual) during read-only CLI checks without explicit service control. Neither guest was authenticated. Do not infer isolation; guest facts need local login and sanitized read-only output. No Wazuh install, production migration, live alert write, commit/push or M11. M09-010 and M10-003 ticket headers now match their passing software evidence; the 35-ticket count is 22 VERIFIED, 3 IMPLEMENTED and 10 BLOCKED.

## Đã hoàn tất

- Đã đọc/đối chiếu mục tiêu, backlog 35 tickets, dependencies, contracts, owner-approval bundle, architecture và roadmap.
- M03–M06 được giữ làm baseline ACCEPTED.
- M07–M10 software implementation và regressions đã chạy; evidence cuối trong `TEST-RESULTS.md`.
- Clean frontend `npm ci` đã chạy thành công trong thư mục `%TEMP%` riêng; tại thời điểm đó 33 tests, typecheck, lint và build 1,611 modules đều pass. Sau regression bổ sung, frontend suite hiện tại đạt 38 tests và build 1,612 modules; typecheck/lint cũng pass. Lockfile/node_modules của workspace không bị thay đổi.
- Ticket headers, assertion tables và backlog đã được cập nhật theo trạng thái software/live/owner thực tế.
- M09 alert list now implements contract filters (severity, agent, rule, source IP, UTC time range, triage state), displays source/ingest provenance and distinguishes stale source. PostgreSQL and browser-local regressions passed; no live DB/source data was used.
- Continuation read-only dashboard check (TV-22) loaded the existing Admin `/dashboard` session and confirmed only the displayed PostgreSQL-backed observations; no refresh/action/write was performed. Narrator was launched but actual speech could not be verified: native accessibility state was unavailable and audio capture requires a model with audio input. Narrator was closed and process absence verified; TV-B06 remains NOT RUN.
- Current Wazuh documentation reconciliation: Wazuh 5.0.0 is current (2026-12-15) and publishes Manager minimum 8 GiB/4 CPU plus Indexer credentials/certificates; Wazuh 4.14 docs permit disabling Indexer and installing Manager without Filebeat, but no Manager-only footprint or 4.14 maintenance end date is published. Keep 4.14.11 as a candidate only, not a confirmed lightweight/support-duration choice. Historical M04–M06 status and M07 stop language were corrected to match owner acceptance and the active M07–M10 goal.
- No application source code changed in the low-resource continuation; `frontend/package.json` only limits Node test concurrency and documentation changed. Latest clean frontend/backend regression runs are recorded in TV-33–TV-37. Earlier documentation secret scan found zero sensitive-pattern matches; no files are staged.
- Low-resource continuation set frontend Node tests to concurrency 1; backend pytest remains sequential (no xdist/worker flags). Latest clean frontend copy completed `npm ci`, JS/JSX typecheck, lint, 38/38 tests and Vite build (1,612 modules) at 22:36–22:38. Backend full suite reran at 22:39:11 and passed 144 + 13 subtests in 34.97 s. See TV-33–TV-37.
- Read-only CPU attribution at 22:24:39 UTC found total CPU at 100% and `MsMpEng` as the top process counter; no Python/pytest process remained. RAM measured 6.29 GiB free at 22:23:58. Defender and user processes were left untouched; see TV-28.
- Resource-only follow-up at 22:27:36 UTC measured 6.32 GiB free RAM and 100% mean total CPU across three one-second samples. It did not refresh provider/service/disk state or attribute CPU load. No process, service, VM, or security setting was changed; see TV-29.
- Follow-up at 22:29:48 UTC measured 6.53 GiB free RAM and 99.0% mean CPU across three samples (97.7%, 99.6%, 99.7%). No provider/service/disk state was refreshed and no host process was changed; see TV-30.
- At 22:31:06 UTC, free RAM was 6.27 GiB and all three CPU samples were 100%. No provider/service/disk state was refreshed and no process, service, or VM was changed; see TV-31.
- CPU counter cross-check at 22:35:58–22:36:00 UTC showed Processor(_Total) 10.9%, 10.9%, and 11.4%; formatted CIM read 7%. Host refresh at 22:34:21 showed 0 running VMs, PostgreSQL Running, no Wazuh Windows service, and C:/D: free 25.97/129.72 GiB. After sequential test runs, 22:40:04 resource check showed 6.96 GiB free and CPU mean 2.0%; no process/service/VM was changed.

## Trạng thái tài nguyên

- `cyberlab`: revision `20261218_01`, 0 bảng `security_%`; xác nhận bằng migration role trong transaction READ ONLY.
- `cyberlab_test`: target dùng cho integration tests; disposable schemas do tests quản lý.
- PostgreSQL service local Running; backend/frontend trả HTTP 200.
- Latest read-only host refresh at 22:34:21 UTC: VMware running list 0; VirtualBox 7.2.20r175154, one registered and zero running; PostgreSQL 18 Running; no Wazuh Windows service; C:/D: 25.97/129.72 GiB free. Earlier read-only inventory found three registered VMware VMs and one registered Kali VM; configured network metadata does not prove guest routes/isolation.
- Không start/stop/change VM, migrate DB thật, import SQLite, phát alert giả, cài dịch vụ hoặc chạy test tạo dữ liệu trên production DB.

## Blockers để mở lại

1. Candidate Wazuh plan remains Manager 4.14.11-1 only, subject to support/signature verification. The one-time approved Ubuntu read-only start/soft-stop was completed; console stopped at GNOME login, so guest OS/resources/routes were not read. Next requires local console login and sanitized read-only output. Do not reuse that completed one-time approval to restart. A separately scoped package/service approval is still required; no tested Manager-only sizing floor is published.
2. Owner duyệt chính xác guest startup/package/agent/network/benign file change và rollback.
3. Owner duyệt backup, exact revisions/DDL/grants và migration `cyberlab` từ `20261218_01`; sau đó mới dùng UI với nguồn thật.
4. Owner duyệt data-write/UAT cho real alert→incident; recipient-role assumption M10-007 cũng cần xác nhận.
5. Owner duyệt diff/file list và xử lý ancestry trước khi Git publish. Không merge `main`, không force-push.

Không còn safe standalone verification nào mở được các gate này. Sau khi có prerequisite, tiếp tục từ bước thấp nhất còn bị chặn; không lặp lại M03–M06 acceptance, không bắt đầu M11.
