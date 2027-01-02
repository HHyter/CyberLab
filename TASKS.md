## 2026-12-28 — xác minh liên kết host-only giữa hai hypervisor

- [x] Kiểm tra read-only topology và thử đường nối VirtualBox→VMware VMnet1 trong phạm vi hẹp. VirtualBox không liệt kê VMnet1 như interface có thể bridge; thao tác không thiết lập được liên kết.
- [x] Rollback ngay NIC phụ Kali về NAT với cable disconnected; xác minh NIC host-only chính không đổi. Không thay routing, firewall, production DB hoặc trạng thái nguồn của VM.
- [ ] Kali→Ubuntu target vẫn BLOCKED: chưa có segment host-only chung đã xác minh và guest console đang không truy cập được. Không chạy simulation hay khẳng định connectivity.

## 2026-12-27 19:52 UTC — Simulation manual result path and lab topology

- [x] Complete the Simulation UI path for explicit manual outcomes; require an in-session timestamped alert link and operator notes, and keep manual latency unknown.
- [x] Enforce the same evidence boundary in Pydantic and the service; add schema/API regression coverage. No migration or manual production-data write; the existing Collector remained enabled during runtime restart.
- [x] Run backend schema tests (8 passed), targeted PostgreSQL Simulation integration (1 passed on `cyberlab_test`), frontend suite (65/65), ESLint, full typecheck, Vite build, Ruff and targeted MyPy; all PASS.
- [x] Restart the project-managed loopback runtime after preflighting `cyberlab`, least-privilege access and zero queued/running VM jobs; health/UI startup checks passed. The enabled Collector later showed five new alert rows, so no zero-ingest claim is made.
- [ ] Preserve the real Kali-to-target simulation as NOT RUN until its isolated networks can communicate and target guest access is available; do not infer outcomes from unrelated alerts.

## 2026-12-27 17:35 UTC — lifecycle timeout fix and live VMware evidence

- [x] Production UI Start job on the general Ubuntu 64-bit VM completed `stopped → running`; VMware provider verified state and audit/job rows were created.
- [x] Production UI Restart reached VMware but timed out at the old 8-second default; provider refresh positively observed `stopped`. The ambiguous job was closed as unconfirmed; no retry was sent.
- [x] Root cause found: only GUI start overrode the 8-second CLI default; graceful shutdown, suspend and resume inherited it. All lifecycle calls now receive a bounded 30-second timeout; provider/worker never replay an ambiguous call.
- [x] Fake-adapter command-timeout regression: M04 provider module 43/43 PASS; full backend 192 passed + 13 subtests; Ruff and MyPy 119 files PASS.
- [x] Deploy timeout fix with guarded local restart; production API health 200 and unauthenticated `/auth/me` 401 after restart.
- [ ] Retest graceful Restart on the already approved general Ubuntu 64-bit VM and shut down cleanly. Browser session is at sign-in; wait for owner to authenticate because credential entry is not automated.
- [ ] Restore Wazuh integration and verify Collector: read-only VMware inventory showed 0 running VMs and Collector `source_error`; the approved `CyberLab-Wazuh` start script was blocked by `Administrator_required`. Owner must run the existing start script in an elevated PowerShell; no other VM or network action is needed.

## 2026-12-27 17:10 UTC — phục hồi VM job ambiguous

- [x] Bổ sung thao tác đóng job `uncertain` thành failed/unconfirmed chỉ khi provider sẵn sàng và có quan sát VM cụ thể, mới hơn job, còn hạn 2 phút.
- [x] Giữ nguyên phase gốc, không gửi lại lệnh provider, `state_after` vẫn null; audit ghi `vm.job.resolve_unconfirmed` với `completion_confirmed=false`.
- [x] UI yêu cầu quyền `vm:operate`, xác nhận rõ, hỗ trợ refresh quan sát và nêu lý do khi chưa đủ điều kiện.
- [x] PostgreSQL regression cô lập kiểm tra stale observation, provider unavailable, đóng job, khóa job được giải phóng và không có provider call; test helper frontend được thêm vào suite.
- [x] Full regression sau khi cô lập workers: backend 192 passed + 13 subtests; frontend 63/63; ESLint, strict typecheck, production build 1,621 modules, Ruff và MyPy 119 files PASS.
- [x] Bootstrap HTTP regression đã PASS sau khi app test vô hiệu hóa VM job, inventory, Collector và metrics workers; không dừng hay thay Collector production.

## 2026-12-27 16:33 UTC — latency evidence cho Simulation

- [x] Tính thời gian phát hiện từ `SimulationSession.started_at` đến timestamp cảnh báo Wazuh đã xác nhận; tính thời gian notification từ `SecurityAlert.event_at` đến bản ghi `Notification` đầu tiên liên kết alert.
- [x] Không nhận latency do client gửi cho `correlated_alert`; timestamp thiếu, không có timezone hoặc đi lùi trả về `null`, không giả định 0 ms.
- [x] PostgreSQL test riêng `cyberlab_test`: 1/1 PASS, đo được 10,000 ms và 2,000 ms từ fixture timestamp cô lập; frontend Simulation test 3/3 PASS; Ruff và MyPy PASS.
- [x] Đổi nhãn UI sang mô tả hai mốc đo; không tuyên bố notification browser-receipt latency.
- [x] Regression cuối sau thay đổi: backend 191 passed + 13 subtests; frontend 62/62; lint, typecheck, build 1,620 modules, Ruff toàn backend và MyPy 76 files PASS. Restart đúng CyberLab backend/frontend PID-tracked; health, hai Simulation routes và source UI mới PASS.
- [ ] Chưa xác minh số đo qua một Simulation ghi vào production; cần phiên thử thật và event đã liên kết. Chưa thực hiện write mới trên `cyberlab`.
- [ ] Live VM lifecycle chưa chạy. Config hiện đọc được `CYBERLAB_JOB_WORKER_ENABLED=true`; truy vấn read-only `cyberlab/public` thấy 1 succeeded, 1 uncertain và không có queued/running lúc kiểm tra. Chưa gửi action vì chưa có VM/action owner chọn rõ.

## 2026-12-27 16:08 UTC — khôi phục luồng Wazuh thật và hoàn thiện correlation lõi

- [x] Dùng preflight `--rebaseline-after-gap` rồi `--apply` đúng `cyberlab/public` với runtime `cyberlab_app`; giữ nguyên 9,019 alert và 2 quarantine, bỏ qua lịch sử tới EOF đã xác minh. Collector sau đó bắt kịp healthy/no-gap.
- [x] Khởi động Collector sau khi source ổn định; Agent 001 active; kiểm chứng genuine FIM alert 9039/rule 554 từ marker đã duyệt → incident 2 → 1 notification → 1 audit `security.incident.auto_create`.
- [x] Tắt lại policy one-shot id 2 ngay sau event; hiện 0 policy bật. Không import lịch sử, xóa alert nguồn, migrate DB hay dùng fixture trong production.
- [x] Bổ sung Simulation alert suggestions có time + asset identity match và explicit confirmation; từ chối `correlated_alert` nếu không có confirmed evidence. PostgreSQL target test 1/1 PASS; frontend Simulation test 3/3 PASS; typecheck PASS; OpenAPI routes có mặt.
- [x] Final regression: backend `190 passed + 13 subtests`; frontend `62/62`; lint, full JSX/TS typecheck, production build (1,620 modules), Ruff và MyPy đều PASS. Không chạy migration hoặc test trên production database.
- [x] Owner Browser UAT xác nhận Narrator đọc được nhãn Notifications và focus quay lại nút sau khi đóng panel bằng Escape.
- [x] Review đúng 14 paths, staged diff, ancestry và secret scan (0 match); commit `a81a693b00055b40c9178e9d349b9e3740f5be1d` đã push lên `origin/feature/final-live-integration`. Không merge `main`, force-push hay rewrite history.
- [ ] Còn mở: browser CSV download cho alert #9039 chưa chạy lại; app-mediated lifecycle trên VM thật chưa chạy; owner chưa nghiệm thu M07–M14. Không chọn/đổi power state VM khác; M15 chưa mở.

## 2026-12-25 11:01 UTC — UFW/runtime follow-up

- [x] Verify owner-provided Manager restart/listener evidence and active UFW inbound scope: host-only Windows to TCP/22, 55000, 1514, 1515; deny inbound by default.
- [x] Recheck production DB target, Agent, cursor and production/UAT liveness read-only; no migration or direct DB write.
- [ ] **GAP — outbound isolation:** outbound is allowed and VMware NAT is the default route; full egress isolation is not proven.
- [ ] **OPEN — live VM lifecycle:** owner must name one exact non-vulnerable VM and action; RAM is not a gate per owner instruction. No job has been sent.
- [ ] Narrator speech and M07–M14 owner acceptance remain open. No M15.

## 2026-12-25 10:52 UTC — Production collector recheck

- [x] Verify exact production DB target/runtime and Alembic head `20261221_03` in read-only mode.
- [x] Verify checkpoint healthy/no-gap/history-skipped, Windows Agent active, and 8,949 alerts stable across two snapshots 35 seconds apart.
- [ ] At this historical snapshot, UFW was not yet verified; superseded by owner-provided confirmation at 11:01 UTC. Keep the exact VM/action, NAT egress-isolation gap, Narrator speech and project-owner acceptance open.

## 2026-12-25 10:47 UTC — Guest/network verification

- [x] Recheck pinned SSH identity, Ubuntu 24.04.5, Manager service, disk, guest interfaces/routes/listeners and read-only alert mount.
- [x] Probe guest TCP 22/1514/1515/55000 via both host-only and NAT addresses: host-only succeeds, NAT-address probes fail.
- [ ] **BLOCKED — active UFW rules:** `sudo -n ufw status verbose` requires interactive guest sudo; readable defaults are DROP inbound, ACCEPT outbound, DROP forwarding. Exact active rules still need owner-run read-only verification.
- [ ] **GAP — full egress isolation:** guest default route remains VMware NAT; no route/firewall changes were made and full egress isolation is not claimed.
- [ ] **BLOCKED — app VM lifecycle:** latest host memory sample 2.54 GiB available, below ≥4 GiB across three samples; exact VM/action approval still pending.

## 2026-12-25 10:36 UTC — Remaining acceptance gates

- [x] Verify production and isolated UAT UI/API liveness; UAT Dashboard is on `cyberlab_test` and no UAT write was made in this check.
- [x] Record read-only host preflight: 2.41 GiB available RAM and 111.05 GiB free on D: at 10:36 UTC.
- [ ] **BLOCKED — live VM lifecycle:** do not submit a job until the owner selects one exact VM/action and host availability is ≥4 GiB across three samples. Then submit only that confirmed action through the production app and verify job, state and audit.
- [ ] **NOT RUN — Narrator:** owner listens to the UAT page heading, Notifications button and open panel; record actual speech/focus feedback. Accessibility-tree output alone is not a PASS.
- [ ] **NOT ACCEPTED — M07–M14:** project-owner acceptance remains required. No M15 work.
- [x] Git checkpoint `cd4e94060e894bd6085feb2a2702d7d42632429a` is pushed to `feature/final-live-integration`; no merge/rebase.

## 2026-12-25 10:32 UTC — production event chain và CSV

- [x] Rebaseline cursor theo EOF đã phê duyệt, giữ nguyên 8,336 alert và 2 quarantine lúc apply; không import historical source rows.
- [x] Kiểm chứng genuine Wazuh FIM alert 8521 → incident 1 → notification → audit success trong `cyberlab/public`; policy acceptance tạm đã disable sau event.
- [x] Sửa SFTP churn bằng reusable pinned SSH/SFTP session và cleanup/reconnect; parser/SFTP 37/37, M07 PostgreSQL 43/43, Ruff/Mypy PASS. Collector đã bật lại qua helper có DB/process guard; post-restart target/health PASS và không phát sinh alert trong snapshot 45 giây.
- [x] Production browser Admin xác nhận Alert #8521, Incident #1 → Alert #8521, một unread Medium notification và Audit `security.incident.auto_create` với `alert_id=8521`.
- [x] Filter CSV Medium; tải file cục bộ 39 dòng, 5,763 bytes; đúng 1 record `id=8521`; `report.export` audit success. SHA-256 `816513DDAF302D4ABC10BA0D37630037B0EE1C7132129031E15CA48C7C84BCA8`.
- [ ] Narrator speech, app-mediated lifecycle action cho VM/action owner chọn và owner acceptance còn mở. M07–M14 **NOT READY**; M03–M06 **ACCEPTED**; M15 chưa bắt đầu.

## Production VM inventory sync + asset link — 2026-12-25 08:47 UTC

- [x] Restart only the tracked CyberLab API/frontend through `scripts\stop.ps1` and `scripts\start.ps1` because the production backend process predated the ignored VMware root update. API health is `ok`; frontend root returned HTTP 200.
- [x] Authenticated provider discovery is complete: 4 VMware VMs (CyberLab-Wazuh running; three lab VMs stopped) and 1 suspended VirtualBox VM.
- [x] Admin UI provider refresh persisted the fifth production VM. Create-from-VM saved Asset #5 (`CyberLab-Wazuh`) and its one-to-one link atomically; hostname/IP remain unknown and blank.
- [x] Read-only post-check is guarded to `cyberlab/public`, `cyberlab_app`, loopback: 5 VM rows, 5 assets, 5 links. Audit confirms successful `inventory.sync`, `assets.create_from_vm`, and `inventory.vm_asset.link` records.
- [x] No VM lifecycle action or migration was run. The one historical `uncertain` VM job remains; no queued/running VM job existed at the restart guard.
- [ ] M07–M14 remains **NOT READY**: event-specific Wazuh downstream proof, local CSV save, Narrator speech, owner-selected app-mediated lifecycle, and owner acceptance remain open. M03–M06 remain accepted; M15 is not started.

## VM inventory recheck — 2026-12-25 08:31 UTC

- [x] Read-only VMware/VirtualBox provider discovery is complete: 4 VMware VMs + 1 VirtualBox VM. `CyberLab-Wazuh` is running; three VMware lab VMs are stopped; Kali is suspended.
- [x] Guarded read-only production DB check confirms 4 VM rows, all four already linked to assets. No power-state action or write occurred.
- [ ] Production inventory is missing the fifth provider-observed VM `CyberLab-Wazuh`; consequently there is no fifth VM-asset link yet. A production provider sync and asset-link write remain pending an authenticated Admin session. Do not report 5/5 linked.

## Verification checkpoint — 2026-12-25 08:23 UTC

- [x] Read-only production guard confirmed `cyberlab/public`, `cyberlab_app`, loopback. Current counts: 6,401 Wazuh alerts, 0 incidents, 0 notifications, 0 enabled policies.
- [x] Verified the two already persisted Windows FIM alerts (IDs 145 and 146) match the approved benign marker; rules 554/level 5 and 550/level 7. This proves alert persistence only, not the downstream incident/notification/export path.
- [x] Collector configuration flag is `true`; API health is `ok`, frontend returns HTTP 200, and Manager API reported both agents active (Windows Agent last seen 08:17:14 UTC).
- [ ] Cursor retains `gap=true`, `initial_history_skipped=true`, offset/observed size 5,675,906. A fresh bounded source read found 2,819 bytes / 3 complete valid records. `wazuh_cursor.py --skip-existing-history` read-only preflight returned `BLOCKED reason=source_or_state_guard_failed` because the production checkpoint and alert table are no longer the empty sentinel. No `--apply`, cursor reset, Collector control, policy change, or production write was performed.
- [ ] Event-specific incident/notification/audit/CSV browser proof and local CSV save, Narrator speech, one owner-selected app-mediated VM lifecycle action, and owner acceptance remain open. M07–M14 is **NOT READY**; M03–M06 remain accepted; M15 is unopened.

## Production asset-link checkpoint — 2026-12-25 08:10 UTC

- [x] Linked all four active production VM records to assets through the authenticated API route. Pre-write guard confirmed `cyberlab/public`, `cyberlab_app`, loopback, 4 VMs, 0 active assets and 0 links.
- [x] Post-write read-only verification confirmed 4 assets/4 links, `virtual_machine` registration, observed VM names only, unknown criticality/type `other`, and no unverified hostname/IP values. Audit confirmed four successful `assets.create_from_vm` and four `inventory.vm_asset.link` events by Admin.
- [ ] Wazuh source cursor/event chain, production event-specific incident/notification/CSV, local CSV save, actual Narrator speech, owner-selected app-mediated VM lifecycle and owner acceptance remain open; M07–M14 is still **NOT READY**.

## Verification checkpoint — 2026-12-25 08:01 UTC

- [x] Read-only production cursor check passed its target guard: `cyberlab/public`, role `cyberlab_app`, loopback. Counts: 5,411 alerts, 0 incidents, 0 notifications, 0 enabled policies.
- [x] Current source generation matches the checkpoint; stored `gap=true` and history-skipped marker are preserved. Offset/observed size `4,745,952`; bounded read has 2,813 bytes / 3 valid complete JSON records / 0 invalid / 0 trailing bytes. No `--apply`, Collector control or production write.
- [x] Check Narrator app/window availability; no Narrator app or targetable window was exposed, so actual speech remains **NOT RUN**.
- [ ] Production incident/notification chain, production CSV save, Narrator speech, live app-mediated VM operation and owner acceptance remain open.

## Verification checkpoint — 2026-12-25 07:57 UTC

- [x] Recheck production and isolated UAT API/UI liveness: HTTP 200 on loopback `8000/5173` and `8014/5177`.
- [x] Update `docs/reports/final-integration/FINAL-ACCEPTANCE-REPORT.md` with the 07:51 browser focus/asset evidence and current liveness result.
- [ ] Keep production event, local CSV save, Narrator, live lifecycle and owner acceptance gates open. No production or VM mutation in this check.

## Verification checkpoint — 2026-12-25 07:51 UTC

- [x] Xác nhận 5/5 VM trong UAT có asset link; không tạo thêm link trùng.
- [x] Làm mới provider observations trong UAT `cyberlab_test`; UI hiển thị 3 VMware stopped, CyberLab-Wazuh running và Kali suspended.
- [x] Hủy hộp thoại Start bằng Escape và Cancel; focus quay về nút Start. Không gửi yêu cầu Queue Start hay đổi nguồn điện VM.
- [x] Frontend regression **62/62 PASS**, lint **PASS**, typecheck **PASS**, production build **PASS**.
- [ ] Giữ các cổng còn thiếu mở: production Wazuh event chain/cursor gap, local CSV save, Narrator speech, lifecycle job qua ứng dụng cho VM/action được chọn, owner acceptance. M07–M14 **NOT READY**; M03–M06 **ACCEPTED**; M15 chưa mở.

## Verification checkpoint — 2026-12-25 07:32 UTC

- [x] Link all five current VM observations to one asset each in guarded UAT only (`cyberlab_test/m12_test_164f760d21a644baa506437ee4b6ab8a`).
- [x] Verify 5 assets, 5 VM links and successful create/link audit counts `5/5`; retain unverified hostname/IP as unknown and use neutral `other` / `unknown` metadata.
- [x] Verify the migration head remains `20261221_03` using the separate migration role in a read-only transaction. No production schema/data change.
- [ ] Keep production event-chain gates open; complete real FIM, event-specific UI/CSV, Narrator and exact owner-selected lifecycle UAT only within their approved scope.

## Verification checkpoint — 2026-12-25 07:22 UTC

- [x] Recheck Windows Agent 001 and Manager transport read-only: API heartbeat active, established TCP/1514 session, accept queue `0/128`; no service/configuration changes.
- [x] Guard production DB and classify only SFTP tail metadata: `cyberlab/public`, `cyberlab_app`, loopback; current-generation read has 3 valid level-3 Manager records and no FIM, while persisted `gap=true` remains visible.
- [x] Inspect existing UAT VM page: three stopped VMware VMs have Start; running Wazuh VM has running-state controls; suspended Kali has Resume. All are unlinked; no lifecycle action was issued.
- [ ] Do not initialize/rebase cursor or restart collection while the persisted source gap remains unresolved. Do not enable a global policy or create another production marker without the required scoped approval.
- [ ] Finish event-specific production UI/CSV, local CSV-save, Narrator speech, and app-mediated lifecycle for an owner-selected VM/action. M07–M14 remains **NOT READY**; M03–M06 accepted; M15 unopened.

## Verification checkpoint — 2026-12-25 07:10 UTC

- [x] Sửa local ignored VMware inventory roots; smoke chỉ đọc nhận diện đầy đủ trạng thái 5 VM thật, không đổi power state.
- [x] Làm mới provider inventory trong isolated UAT `cyberlab_test`; xác minh ba VMware stopped, `CyberLab-Wazuh` running và Kali suspended/Resume, không yêu cầu asset link.
- [x] Sửa transaction cleanup cho notification WebSocket; M07 PostgreSQL **38/38 PASS**, Ruff/Mypy PASS, hypervisor regression **43/43 PASS**, UAT runtime không còn `idle in transaction`.
- [ ] Chờ phê duyệt mới trước khi tạo FIM marker production/bật policy global; sau đó xác minh tuyến production theo event thật.
- [ ] Hoàn tất CSV local-save, Narrator speech, lifecycle action trên VM được chọn và owner acceptance. M07–M14 **NOT READY**; không mở M15.

## Verification checkpoint — 2026-12-25 06:52 UTC

- [x] Confirm Wazuh Agent 001 active through CA-verified Manager API; record the owner-provided live Manager listener snapshot without changing service state.
- [x] Reconfirm production database target and supported Alembic head; keep all production queries read-only.
- [x] Recheck the real source tail by pinned SFTP and bounded parsing: generation matches, five valid complete records, no malformed/partial lines, and no Windows Agent/FIM record in this tail. Preserve `gap=true` and skipped-history marker.
- [x] Confirm production/UI/UAT health and inspect the existing isolated UAT Audit view without submitting forms.
- [ ] Obtain a fresh narrowly scoped authorization before creating a genuine production FIM marker or enabling the global threshold policy; verify the event-specific downstream chain only after that gate.
- [ ] Complete local production CSV-save evidence, actual Narrator listening, and app-mediated lifecycle on an exact owner-selected VM/action.
- M07–M14 remains **NOT READY**; M03–M06 remain accepted; M15 is not started.

## Verification checkpoint — 2026-12-25 06:34 UTC

- [x] Read-only confirm Wazuh Agent 001 active and Manager listener queue drained (`0/128`), with one established host-only session; preserve prior transport failure evidence as historical, not current state.
- [x] Recheck production/UAT HTTP health and production Alembic revision `20261221_03`; no migration.
- [x] Recheck production Wazuh ingestion metadata: 1,613 alerts, 0 incidents/notifications/enabled policies; cursor is still explicitly `gap=true`. Current source slice has three complete valid Manager-local level-3 records and no syscheck field. Do not clear or skip the gap.
- [x] Refresh isolated UAT Audit page: 85 audit records rendered; Dashboard is UAT-only. No UAT write.
- [ ] **NOT RUN:** new genuine Windows FIM event and event-specific production Dashboard/Notification/Incident/Audit/CSV evidence. There is no enabled policy; the current policy model is global by rule level. Obtain explicit narrowly scoped owner authorization before any production marker/policy write.
- [ ] **NOT RUN:** actual Narrator speech. CUA loopback audio capture is unavailable to this model; do not infer speech from DOM/AX output.
- [ ] **NOT RUN/BLOCKED:** app-mediated VM lifecycle. No VM was selected for lifecycle testing in this checkpoint and no power action was performed.
- M07–M14 remains **NOT READY** for owner acceptance; M03–M06 stay accepted; do not start M15 or merge `main`.

## Collector và live Wazuh ingestion — 2026-12-25 06:11 UTC

- [x] Khởi động lại đúng backend/frontend loopback đã theo dõi, bật Collector được duyệt; giữ tắt worker VM-job, inventory và metrics. Guard database, health/OpenAPI/UI đạt.
- [x] Xác minh Agent 001 trên Manager active và Collector đẩy cursor generation hiện tại lên trong khi vẫn giữ `gap=true`.
- [x] Xác nhận số liệu DB thật ở lần đọc mới nhất: 625 cảnh báo; 0 incident, notification và policy bật. Không tạo policy hoặc FIM marker.
- [ ] Đăng nhập trình duyệt production và kiểm tra Dashboard, Notification, Incident, Audit, CSV với bản ghi live. Tab hiện ở `/login`; chưa nhập credential.
- [ ] Tạo và xác minh một sự kiện FIM lành tính thật theo phê duyệt mới có phạm vi cụ thể; kiểm tra metadata `syscheck` mà không lộ raw log. Sau đó xác minh các bước downstream nếu policy được duyệt rõ ràng.
- [ ] Hoàn tất lưu CSV cục bộ, Narrator, VM lifecycle qua ứng dụng và nghiệm thu owner. M07–M14 vẫn **NOT READY**.

## Production cursor/data recheck — 2026-12-25 06:01 UTC

- [x] Kiểm tra production chỉ đọc: target chính xác `cyberlab/public`, role `cyberlab_app`, loopback; 394 cảnh báo, 0 incident/notification/policy bật.
- [x] Xác minh cursor đang theo source generation hiện tại tại byte 43.560 và vẫn giữ `gap=true`; file SFTP 47.130 byte, còn 3.570 byte chưa đọc / bốn JSON hoàn chỉnh.
- [x] Đính chính câu “Collector đang tắt”: `.env` đặt cờ `true`, nhưng chưa xác minh được giá trị hiệu lực trong tiến trình hoặc tiến trình gây ra cursor/dữ liệu tăng. Không dừng/khởi động lại trong lần rà soát chỉ đọc này.
- [ ] Kiểm tra metadata source còn lại bằng tổng hợp bảo vệ riêng tư; xác minh có bản ghi pending/đã lưu nào là FIM thật không. Không in raw Wazuh payload.
- [ ] Xác nhận tiến trình/phạm vi Collector trước khi thay đổi. Incident/notification, bằng chứng UI/CSV theo sự kiện, Narrator, VM lifecycle qua ứng dụng và nghiệm thu owner vẫn còn mở.

## Wazuh generation-gap regression — 2026-12-25 05:52 UTC

- [x] Record the latest read-only Manager transport snapshot: active unit, no restart, empty TCP/1514 accept queue and one established host-only session. This is current state evidence, not a root-cause explanation for the earlier backlog.
- [x] Add an SFTP regression proving that an unavailable old generation falls back to byte zero of the current generation and reports a gap.
- [x] Add a PostgreSQL regression in isolated `cyberlab_test` schemas proving current-generation ingestion preserves the gap flag and does not create an incident for the level-3 fixture.
- [x] Verify parser suite **36/36 PASS**, targeted PostgreSQL Collector tests **2/2 PASS**, and Ruff **PASS**.
- [ ] Obtain fresh scoped owner authorization before enabling production Collector or writing real current-generation alerts/cursor. Do not clear the gap or skip source records.
- [ ] Produce a new approved genuine FIM event and verify event-specific Dashboard, Notification, Incident, Audit and CSV; complete local CSV-save, Narrator and app-mediated VM lifecycle evidence. M07–M14 remains **NOT READY**.

## M07–M14 live integration continuation — 2026-12-24 18:10 UTC

- [x] Guarded read-only diagnosis confirmed the production Wazuh EOF tail is stable and consists of exactly 3,835 NUL bytes; source file and cursor were unchanged.
- [x] Fix parser deadlock on impossible raw-NUL JSON tail by metadata-only quarantine; preserve ordinary incomplete JSON behavior.
- [x] Run parser + PostgreSQL integration tests on the isolated test database (71 passed) and targeted Ruff (PASS).
- [x] Verify production/UAT health and anonymous protected-route response without credentials or writes.
- [x] Deploy the parser correction through the guarded backend restart; verify the exact production quarantine range/hash, cursor at EOF, healthy/no-gap status, unchanged source and unchanged live alert counts.
- [ ] Restore/verify Windows Agent heartbeat, create one new genuine FIM event, and verify its production event chain. No Agent key replacement or force enrollment was performed.
- [ ] Finish the new event-specific production UI/CSV checks and local file-save verification, Narrator, and exact app-mediated VM lifecycle evidence; prior isolated role/interaction UAT remains PASS. M07–M14 remains **NOT READY** pending these gates.

## Browser UAT login accessibility — 2026-12-24 08:55 UTC

- [x] Kiểm tra accessibility tree và label association cho login UAT; password input là `type=password` và required.
- [x] Kiểm tra Tab / Shift+Tab focus order trong login form, không gửi credentials hoặc submit form.
- [x] Sửa và xác minh visible focus ring trên login: contrast 7.37:1 với nền trắng; frontend test 62/62, lint và build PASS sau sửa.
- [ ] Xác minh Narrator speech bằng owner observation; không suy ra kết quả từ accessibility tree hoặc focus-ring test.

## Wazuh SFTP owner diagnostic — 2026-12-24 09:02 UTC

- [x] Ghi nhận output chỉ đọc: bind mount `disabled`/`inactive`, `not-mounted`; Manager file size 18,852,518 bytes, mode `640`, owner/group `wazuh:wazuh`.
- [x] Xác nhận trong vùng restricted SFTP directory traversal PASS nhưng `alerts.json` missing/file read FAIL.
- [ ] Không start mount hoặc collector khi source vẫn chưa sẵn sàng và chưa duyệt history-skip; khi được phê duyệt, chạy lại source identity/EOF preflight trước mọi write.
- [ ] Hoàn tất alert-backed production chain, Narrator, app-mediated VM lifecycle và owner acceptance. Không mở M15.

## Cursor recovery và live source recheck — 2026-12-24 08:42 UTC

- [x] Cho phép guarded EOF-baseline tiếp tục từ đúng sentinel `degraded/source_unavailable`; giữ nguyên từ chối mọi state không tương thích.
- [x] Regression trên PostgreSQL test DB: `tests/test_m07_security_postgres.py` **36/36 PASS**; targeted Ruff/Mypy **PASS**.
- [x] Read-only production guard xác nhận đúng `cyberlab/public` / `cyberlab_app`; không có alert hoặc quarantine. Không áp dụng baseline production.
- [ ] Guest owner diagnostic xác nhận trạng thái bind mount/chroot và quyền đọc của SFTP account.
- [ ] Owner phê duyệt một lần bỏ qua history tại EOF sau khi SFTP source/preflight `READY`; sau đó mới nối Collector và event mới đã duyệt.
- [ ] Xác minh Dashboard/Notification/Incident/Audit/CSV từ alert production thật. Narrator, VM lifecycle qua app và owner acceptance vẫn mở.

## Guarded Wazuh cursor preflight — 2026-12-23 19:35 UTC

- [x] Add a one-time checkpoint baseline tool with read-only default and explicit `--apply`.
- [x] Guard exact production database/runtime role, missing-source sentinel, empty alert/quarantine state, pinned SFTP metadata and Collector advisory lock.
- [x] Run PostgreSQL M07 security/collector regressions (32/32), Ruff and Mypy; no migration added.
- [x] Run only the read-only CLI preflight; it remained BLOCKED while SFTP was intentionally unmounted. No `--apply`.
- [ ] Obtain owner approval before skipping existing history, starting the mount, or creating one new marker.

## Wazuh SFTP source and UAT continuation — 2026-12-23 19:22 UTC

- [x] Correct the SFTP bind-mount systemd ordering cycle; validate and leave the unit disabled/inactive so collection cannot start implicitly.
- [x] Verify Manager alert-file metadata without printing raw records; five records reference the approved FIM directory.
- [x] Verify production target, counts and cursor in a read-only transaction; no historical source data was ingested.
- [x] Verify current-source Admin login, Dashboard and keyboard navigation to Roles in the guarded UAT schema.
- [ ] Obtain scoped approval for a guarded cursor baseline and one new benign event; do not expose the existing history while the cursor is at zero.
- [ ] Complete production event chain, Narrator listening, app-mediated VM lifecycle and owner acceptance. No M15.

## Post-owner Wazuh VM and Agent revalidation — 2026-12-23 16:06 UTC

- [x] Confirm owner `vmrun list` output against current provider listing: exact `dedicated Wazuh VM.vmx` is running.
- [x] Verify strict host-key-pinned SSH, active Manager, and current CA-verified API status: `<registered-windows-agent>=active`.
- [x] Verify pinned SFTP metadata only: no `alerts.json`, 0 payload bytes; production Collector remains disabled.
- [ ] Verify effective UFW rules with owner-interactive sudo; no firewall changes without review.
- [ ] Obtain separate production event/policy approval and remaining owner Narrator/lifecycle acceptance.

## Live Wazuh integration refresh — 2026-12-23 16:00 UTC

- [x] Recheck exact guest state; strict host-key-pinned SSH and Wazuh Manager service are active.
- [x] Independently verify Wazuh API via configured CA: Manager 4.14.11, two agents, Windows endpoint active.
- [x] Read `alerts.json` metadata only through pinned SFTP; file not created, 0 payload bytes, no event.
- [x] Verify host-only vs NAT-address port reachability; host-only ports pass, NAT-address ports fail. Guest NAT default route remains; UFW effective policy is NOT VERIFIED because sudo requires interactive authentication.
- [ ] Owner runs `sudo ufw status verbose` interactively and shares output only; no firewall mutation.
- [ ] Obtain explicit production event/policy/Collector approval; do not create a FIM event before it.
- [ ] Complete Narrator listening, select a separate safe VM/action for app-mediated lifecycle, and obtain M07–M14 owner acceptance. No M15, merge or Git publication.

## Wazuh live integration continuation — 2026-12-23 15:53 UTC

- [x] Record owner-run Windows Agent wrapper result: version 4.14.11-1, Running/connected, approved FIM-only scope; no MSI rerun or event.
- [x] Recheck host/provider and app endpoints read-only. Production and isolated UAT HTTP surfaces return 200 on loopback; no VMs are currently running.
- [x] Attempt start of only the previously approved `dedicated Wazuh VM` VM. `vmrun` returned `Unknown error`; `VMAuthdService` is stopped and `Start-Service` was denied to the non-elevated process. No VM state/configuration changed.
- [ ] Owner runs the exact VM start block in Administrator PowerShell; then independently verify Manager version, host-key-pinned SSH and Windows Agent heartbeat.
- [ ] After separate explicit approval, run the genuine production FIM event/Collector path; do not create an event before approval.
- [ ] Complete owner Narrator listening and app-mediated lifecycle evidence, then update acceptance report. M07–M14 remain NOT READY; do not start M15 or publish Git.
- [x] Check Browser UAT harness and current Chrome target read-only. No Playwright/Cypress E2E harness exists; Chrome is on an unrelated page, so no input was sent and prior PASS evidence was not repeated.

## Wazuh endpoint verification — 2026-12-23 09:54 UTC

- **PASS:** Owner-run elevated recovery wrapper reports Wazuh Agent 4.14.11-1 installed, service Running/Automatic and connection `connected`; scope is FIM under `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test` only. Windows Event Logs, Syscollector, SCA, rootcheck and Active Response are disabled. No FIM event was created.
- **PASS — independent read-only check:** current configured Manager API returned Wazuh 4.14.11, two agents, and `<registered-windows-agent>=active`.
- **OPEN:** production Collector and production event chain remain disabled/unrun pending approval for the production writes and the level-5 policy's global effect. Narrator speech, exact live VM lifecycle UAT and owner acceptance remain open. M03–M06 stay accepted; M07–M14 are not accepted.

## Current Wazuh connection checkpoint — 2026-12-23 10:47 UTC

- [x] Confirm the owner-run wrapper reports Windows Agent 4.14.11-1 Running/connected and the approved FIM-only scope; MSI was not rerun and no FIM event was made.
- [x] Independently verify over CA-checked, read-only Manager API: two agents and `<registered-windows-agent>=active` on Wazuh 4.14.11.
- [x] Run focused parser/helper regressions: 32 parser tests, 40 helper tests + 23 subtests, and the Agent config/diagnostic PowerShell scripts all PASS.
- [x] Recheck production and UAT loopback UI/API GET health (all HTTP 200), production OpenAPI (78 paths), and pinned SFTP metadata (0 bytes/no payload).
- [ ] Keep production Collector disabled until the owner explicitly approves its policy and one genuine benign event; verify the full production chain only after approval.
- [ ] Finish UFW read-only evidence, owner Narrator check, selected VM lifecycle gate, final report and owner acceptance. Host free RAM is 2.83 GiB, so no additional guest was started.

## Production DB target/least-privilege checkpoint — 2026-12-23 10:53 UTC

- [x] Guard and inspect the production target using a read-only transaction and the migration role: `cyberlab`/`public`, revision `20261221_03`, zero security policies and zero `local-manager` checkpoints.
- [x] Verify `cyberlab_app` is denied access to `alembic_version` (SQLSTATE 42501); no broad grant was added.
- [ ] Leave Collector/policy/event disabled until the owner responds to the exact production-write approval request.

## Live Wazuh gateway ACL check — 2026-12-23 10:55 UTC

- [x] Verify CA-checked live gateway denies agent-key GET (403) and write-method POST (405) without printing credentials or payload.
- [ ] Keep one genuine production event and downstream verification behind the exact owner approval; no Collector write occurred in this check.

## Wazuh Manager-only deployment readiness — 2026-12-22 02:25 UTC

- **PASS — local preflight:** the signed Wazuh Manager 4.14.11-1 amd64 package digest, pinned Ubuntu host key, local SSH tools, guest setup scripts and host-only adapter matched the reviewed deployment profile. A pinned key-only SSH attempt was rejected; no authenticated session or guest mutation occurred.
- **PASS — local tests:** 17 isolated deployment/security tests passed, including a regression for staging cleanup across package-install success/failure. PowerShell parser, Bash syntax and Python compile checks passed. Read-only inspection of the verified DEB postinst confirmed its service group is wazuh; the guest bootstrap now uses that actual package identity.
- Closed an unnecessary exposure before deployment: initial guest firewall rules now allow only host VMnet1 traffic to SSH/22 and the read-only API gateway/55000. Agent listener/enrollment traffic is not opened until a separate endpoint is selected and verified. Staging files are removed only from the validated task-generated temporary directory.
- Wazuh 4.14.11 RBAC maps agent-key export to the broad agent:read action. The prepared design confines the Wazuh API to guest loopback and places a TLS gateway on host-only 55000; route policy allows only authentication, manager info and bounded agent-list reads. Agent-key, configuration, write and unrecognized API routes are denied. This is code/test evidence only; the guest gateway is not installed.
- **BLOCKED — interactive guest credentials:** Manager package installation, service startup, live API negative tests, restricted SFTP, Collector configuration, Agent choice/enrollment and genuine FIM evidence have not run. The owner must enter Ubuntu account/sudo credentials in the PowerShell prompts when available; no password was placed in source or logs.
- Host snapshot: 2.28/15.19 GiB free RAM, average CPU load 27%, D: 115.3 GiB free; only the dedicated dedicated Wazuh VM VM is running. The owner waived the earlier headroom delay. No other VM, database, process or host network was changed.

## Open live gates — 2026-12-23 08:37 UTC

- **DONE:** current read-only Manager/guest service and host-only port checks; isolated PostgreSQL test target guard; source fix and targeted regressions for the Windows Agent XML declaration failure.
- **NEXT:** owner runs the elevated in-place Agent recovery wrapper; verify Windows service/state and Manager heartbeat. Do not reinstall MSI or create an FIM event unless the Agent is connected and the approved event gate is separately granted.
- **OPEN:** production Collector/event chain requires a specific production-write approval; real VM lifecycle requires an exact VM/action approval and worker gate; Narrator speech requires owner listening or compatible audio capture. M07–M14 remain unaccepted. No M15, production DB mutation, Git publication or merge.

## Agent recovery recheck — 2026-12-23 08:42 UTC

- **READ ONLY:** host `WazuhSvc=Running/Automatic`, state file present. Manager read-only API sees only built-in agent `000`; Windows host Agent is not enrolled/connected.
- **BLOCKED:** elevated wrapper refused because partial-install recovery requires `WazuhSvc` stopped. It did not apply the XML writer fix. Do not rerun while Running.
- **OWNER ACTION:** execute the read-only Admin diagnostic once; then use the actual XML/scope/log evidence to choose guarded service recovery. No production event, production DB write, VM lifecycle action or Git publication is authorized by this status.

## M08 agent placement finding — 2026-12-21 16:08 UTC

- Wazuh 4.14.11 Manager and Agent DEBs are mutually conflicting; Agent must be installed on a separate supported target. The current Manager guest stays Manager-only. No suitable agent target has been selected; inventory names alone are insufficient proof. Keep Metasploitable2 excluded.
- Future Agent connection requires an approved, verified host-only path and minimum listener/enrollment exposure to the chosen endpoint. No guest firewall, listener, agent, service, VM or database was changed.
- Installer remains at guest profile handoff. Package-manager dependency resolution and runtime smoke remain NOT RUN.
## Resource gate update — 2026-12-21 16:06 UTC

- Ubuntu Server installer vẫn chờ owner ở Profile configuration. RAM host ổn định 2.14/2.14/2.14 GiB (mẫu tức thời 2.27 GiB), trên 2 GiB floor nhưng chưa đủ dư địa cho build/install nặng. D: còn 116.39 GiB; VMware `vmem` 4 GiB, VMDK mới khoảng 0.01 GiB.
- Hoãn Manager/Agent deployment và các workload nặng đến khi có thêm RAM/guest facts. Chỉ VM `dedicated Wazuh VM` đang chạy; không dừng tiến trình owner.
## Cập nhật mới nhất — PCIe recovery và Ubuntu installer — 2026-12-21 16:04 UTC

- **PASS:** sửa PCIe slot mapping riêng cho `dedicated Wazuh VM`; Workstation settings và runtime `vmware.log` xác nhận 4096 MiB/2 vCPU, NAT + VMnet1. VM đã boot ISO chính thức tới Ubuntu Server 24.04.5 profile screen; lỗi PCIe không còn.
- **PASS:** RAM trước boot 4.07/4.06/4.05 GiB; sau boot 4.84/4.82/4.67 GiB. Chỉ VM mới được chạy; không bật VM khác.
- **PASS:** Agent 4.14.11 embedded GPG signature và signed member hashes/sizes; SHA-512 sidecar đã PASS trước đó. Không cài package.
- **BLOCKED:** Ubuntu installer chờ owner đặt tài khoản/mật khẩu sudo và xác nhận ổ ảo 60 GB; bật OpenSSH. Sau đó còn xác minh guest network/storage/SSH identity.
- **NOT RUN:** Wazuh Manager/Agent, Collector, genuine event, DB mutation và owner acceptance. Không Git stage/commit/push.
# CyberLab Manager — Milestone Task Plan

## Trạng thái vận hành hiện tại — 2026-12-22 04:42 UTC

- **PASS:** production `cyberlab` vẫn ở Alembic head `20261221_03` qua `--verify-head` chỉ đọc. PostgreSQL service đang Running; API health 8000/8011 đều HTTP 200; OpenAPI lần lượt 78/66 paths; UI/API listener 5173/5174/8000/8011 đều bind `127.0.0.1`.
- **PASS:** Wazuh Manager 4.14.11 thực trả API read với TLS CA đã cấu hình; Wazuh trả agent nội bộ `000` ở trạng thái active. Collector SFTP đọc chỉ metadata, file size 1,139,429 bytes, payload trả về 0 bytes và đánh dấu bỏ qua lịch sử cũ. Không ingest hoặc ghi database.
- **PASS:** PostgreSQL regressions Wazuh/security `58 passed`; helper/integration policy `28 passed`; Ruff và Python compile trên các file helper Wazuh đều PASS. Frontend Browser UAT gần nhất vẫn là 61/61 test, lint, typecheck, build PASS theo `BROWSER-UAT.md`; không chạy lại các suite đã PASS.
- **BLOCKED:** Windows Agent MSI 4.14.11-1 đã xác minh Authenticode/SHA-512 nhưng chưa cài: process hiện tại không có Windows Administrator token. Agent listener/enrollment ports 1514/1515 chưa mở. Manager internal agent `000` không thay thế kiểm tra endpoint Windows.
- **BLOCKED:** Collector worker giữ disabled để tránh ghi dữ liệu live. FIM event thật và chuỗi PostgreSQL → Dashboard → Notification → Incident → Audit → CSV chưa chạy; cần phê duyệt riêng cho đúng thư mục FIM, enable worker và một event production.
- **NOT RUN:** spoken screen-reader test (không có audio-input phù hợp); VM lifecycle live action; owner acceptance M07–M14. M03–M06 vẫn ACCEPTED; không bắt đầu M15.
- Host có 3.02/15.19 GiB RAM khả dụng sau các test gọn; chỉ `dedicated Wazuh VM` đang chạy. Không dừng process hoặc VM nào.
- Không stage/commit/push, không đổi schema/dữ liệu, không copy UAT/fixture sang `cyberlab`.


## Checkpoint trước — VM Wazuh riêng (2026-12-21 15:35 UTC; đã superseded)

Owner yêu cầu không cài Wazuh lên guest Ubuntu 26.04 hiện có. VM mới `dedicated Wazuh VM` đã được chuẩn bị ngoài repository với Ubuntu Server 24.04.5 ISO đã xác minh chữ ký/checksum, 2 vCPU, 4 GiB RAM, VMDK growable 60 GB trên D:, NAT + VMnet1 host-only, không bridged. Wazuh 4.14.11-1 Manager package, signed APT metadata, embedded DEB signature và member hashes đều PASS. Các trạng thái trước trong file nói GPG NOT RUN/target chưa chọn là lịch sử và đã được supersede bởi [báo cáo VM riêng](docs/reports/m07-m10/M07-WAZUH-DEDICATED-VM.md).

- **PASS:** versioned Wazuh docs confirm Ubuntu 24.04 and Manager minimum 2 GB/2 CPU; signed Ubuntu ISO; signed Wazuh repository metadata; exact package SHA-256 and embedded DEB signature/member hashes; VM definition matches requested dimensions and no-bridge topology.
- **BLOCKED:** boot/install guest because host RAM is below stable 6 GiB launch gate; then verify guest OS/network, >=20 GiB free on `/var/ossec` volume before first Manager start, no-Indexer startup, API/SFTP access and real Collector connection.
- **NOT RUN:** no Wazuh Manager or Agent install/start, no real alert, no production DB write/migration, no existing VM change, no Indexer/Dashboard/Prometheus/Grafana, and no Git stage/commit/push.
- Owner must finish Ubuntu Server installer and create a local sudo account/enable OpenSSH; exact steps and sanitized read-only fact block are in the linked report. M07 stays unaccepted.

**Live integration refresh 2026-12-21 13:45 UTC:** production `cyberlab` read-only Alembic verification PASS at `20261221_03`; production API/UI 8000/5173 return 200 and expose 78 OpenAPI paths. Existing UAT 8011/5174 returns 200 but API exposes 66 paths and targets an older isolated `cyberlab_test` schema at `20261219_02`; do not use it for current-source UAT. All app listeners are loopback-only; PostgreSQL service is Running. Host free RAM is 3.78 GiB. Ubuntu guest facts and SSH identity are still pending. Wazuh package SHA-512 matches PASS, GPG signature NOT RUN; no install, alert, VM operation, DB write, or Git write occurred.

**Git/resource recheck 2026-12-21 13:50 UTC:** branch/HEAD remain `feature/final-live-integration` / `bcc9ca135613831267b81edbfb3e8b52105a03aa`; 19 paths changed, 0 staged; diff checks PASS and secret-pattern scan has 0 matches. No commit/push. Host policy rejected cleanup of two exact task-created Wazuh DEBs before execution; both remain in `%TEMP%` outside the repository.

**Guest console refresh 2026-12-21 13:53 UTC:** read-only VMware capture shows a desktop background but no terminal or guest facts; no input was sent. GPG verifier is absent from PATH/checked standard locations and project Python modules; no software installed. Guest OS/resources/routes/isolation and GPG signature remain unverified.

**Ubuntu Server console refresh 2026-12-21 16:20 UTC:** the dedicated VM now boots Ubuntu Server 24.04.5 LTS and the owner-visible console is logged in. Guest login banner reports `/` 27.86 GB (23.2% used); exact `df`/partition layout remains needed against a 60 GiB virtual disk. Host-only VMnet1 + NAT VMnet8 are configured with no bridge, and host TCP/22 reachability over NAT PASSes. WSL OpenSSH host key matched the public key shown by cloud-init in the owner console and is pinned in a user-local file outside Git. No client key or SSH login was attempted. Host free RAM is ~2.71 GiB, so no Wazuh install started. The guest is intentionally headless; CyberLab is the GUI. Latest evidence and remaining gates are in `docs/reports/m07-m10/M07-WAZUH-DEDICATED-VM.md` and `docs/reports/final-integration/LIVE-INTEGRATION-RESULTS.md`.

**Git checkpoint audit 2026-12-21 13:22 UTC:** branch `feature/final-live-integration`, HEAD equals origin at `bcc9ca135613831267b81edbfb3e8b52105a03aa`; 19 modified paths, 0 staged, `git diff --check` PASS, 0 high-confidence secret-pattern matches. No stage/commit/push; current paths are outside the previous reviewed 93-path set.

**Production schema check 2026-12-21 13:18 UTC:** `python -B -m app.tools.db_migrate --verify-head` (backend venv) completed read-only and reported `cyberlab` at supported head `20261221_03`. No migration or data write occurred.

**Wazuh artifact integrity 2026-12-21 13:14 UTC:** downloaded Manager (642,427,378 bytes) and Agent (13,673,850 bytes) 4.14.11 Ubuntu amd64 DEBs from the official HTTPS package host and compared each to its official SHA-512 sidecar: **PASS**. The Manager transfer resumed successfully after HTTP reset using byte ranges. No package was installed. Host lacks `gpg`/`gpgv`; embedded GPG signature is **NOT RUN**. Public `.deb` files remain in `%TEMP%`, outside the repository; cleanup attempt was rejected by host execution policy. Guest OS/resources/isolation and scoped deployment approval remain outstanding.

**Production loopback smoke 2026-12-21 13:07 UTC:** GET UI, Health API and OpenAPI returned HTTP 200; OpenAPI exposes 78 paths. Listeners on 5173/8000 bind only `127.0.0.1`. This is an availability/API-surface check, not proof of database connectivity or Wazuh operation. No DB write/migration occurred; last read-only DB revision remains `20261221_03`.

**Guest reachability 2026-12-21 13:05 UTC:** after the owner reported Ubuntu open, read-only VMware inventory still showed one running guest and VMware Tools returned an address (withheld). Guest TCP/22 and TCP/55000 remain closed; host has 3.95 GiB free RAM. No login or guest command was sent. Guest OS/resource/network/package facts remain pending the read-only console block in `docs/reports/m11-m14/OWNER-UAT.md`.

**Wazuh package / regression update 2026-12-21 13:06 UTC:** official 4.14.11 Ubuntu amd64 Manager and Agent DEB names and SHA-512 sidecars were confirmed from versioned package documentation; package bytes and signatures were not downloaded/verified (**NOT RUN**). Frontend current-source suite 61/61, strict JS/JSX typecheck, ESLint and Vite build (1,619 modules) passed. RAM before build 4.11 GiB free. Owner has opened Ubuntu; guest facts still await a read-only terminal report. No installation, guest setting, production DB, VM power, or Git history changes.

**Wazuh/guest checkpoint 2026-12-21 12:41 UTC:** official Wazuh 4.14.11 server docs distinguish Manager-only (2 GiB/2 CPU minimum, 4 GiB/8 CPU recommended; 20 GB free on `/var/ossec` before first start) from all-in-one 1–25-agent Quickstart (8 GiB/4 vCPU/50 GB). VMX metadata of 4 GiB/2 vCPU meets only the Manager minimum; guest OS, free capacity, isolation and package signature are unverified. VMware has one owner-opened running guest, VirtualBox none; host RAM snapshot 4.01 GiB free. No Wazuh/SSH/network/VM/database mutation or real event. Desktop automation could not activate VMware twice and sent no input; owner needs to unlock/open a terminal and run the read-only guest fact commands in `OWNER-UAT.md`. Exact evidence: `docs/reports/final-integration/LIVE-INTEGRATION-RESULTS.md`.

**Guest reachability follow-up 2026-12-21 12:51 UTC:** `vmrun getGuestIPAddress` succeeded without exposing the address. Host TCP checks to guest 22/55000 both returned closed; no auth attempt, config change, install, or Wazuh/SSH work. This does not prove guest OS/package state or exclude loopback-only listeners.

Kế hoạch này bám theo CyberLab Specification v2.0 trong `docs/architecture/project-structure.md` và `docs/09-roadmap.md`. Mỗi milestone chạy trên branch riêng. Chỉ thực hiện milestone vừa được người dùng phê duyệt; sau nghiệm thu phải dừng.

**Checkpoint hiện tại 2026-12-21 11:39 UTC:** production `cyberlab` đã được xác minh chỉ đọc ở revision `20261221_03`, có 39 bảng cơ sở; đủ bảy relation M04–M14, 31 dòng `resource_metrics` và sáu bảng inventory mới đang rỗng. API/UI production trả HTTP 200; OpenAPI production có 78 path. Guest Ubuntu đang chạy nhưng console khóa PIN; VMX khai báo 4 GiB/2 vCPU, NAT + VMnet1; SSH TCP/22 đóng. Host RAM còn 3.76/15.19 GiB. UAT API 8011 còn source cũ (66 path), không dùng làm UAT current-source. Wazuh 4.14.11 là ứng viên; chưa cài Wazuh/SSH, đổi mạng hoặc tạo alert thật. M03, M04–M06 vẫn ACCEPTED; M07–M14 chưa owner-accepted. Git ở `feature/final-live-integration`/`bcc9ca135613831267b81edbfb3e8b52105a03aa`; có sáu file tài liệu unstaged (`TASKS.md`, `PROGRESS.md`, `CHANGELOG.md` và ba báo cáo), `git diff --check` PASS, secret-pattern scan không match. Không commit/push trong checkpoint này.

**Historical gap-closure snapshot 2026-12-20 20:27 UTC (superseded by checkpoint below):** M03 và M04–M06 vẫn `ACCEPTED`. GAP-06 đã có slice PostgreSQL network/interface/IP CRUD, migration `20261221_02`, `networks:manage` Admin/Operator, validation CIDR/subnet, RBAC/audit và UI gọi API. Isolated Admin Browser UAT trên `cyberlab_test` tạo network/interface/IP, sửa network, hủy delete và xác minh audit; schema tạm đã xóa. Current-source Analyst UAT xác minh Users/Roles bị ẩn, direct `/users` bị từ chối, Reports/Profile được mở. Operator/Viewer current-source checks chưa chạy. Audit UI nay lọc được network/interface/IP. Backend 163 passed + 13 subtests; frontend 57/57; lint, strict typecheck, build, Ruff, MyPy 74 files, compileall và Alembic graph PASS. Production migration chưa chạy. Asset groups/tags và composite VM restart còn là gaps riêng tại thời điểm đó; M07–M14 live/owner gates còn mở. Không đổi host/guest network, production `cyberlab`, VM state hoặc Git history.

**Final integration checkpoint 2026-12-20 21:51 UTC:** M03 và M04–M06 vẫn `ACCEPTED`; M07–M10/M11–M14 chưa owner-accepted. GAP-04/05 asset groups/tags và composite VM restart đã triển khai, kiểm thử trong PostgreSQL schema cô lập, không migrate production. Working tree: 91 candidates (68 tracked modifications, 23 untracked), 0 staged; branch `feature/final-live-integration`, HEAD `2829c97818fe24d0a44c0862bfce3942f659fa77` = `origin/main`. Backend 167 passed + 13 subtests; frontend 60/60; strict typecheck, lint, build 1,619 modules, Ruff, MyPy 94 files, compileall, Alembic drift check, diff/secret scan PASS; một deprecation warning. Local Alembic head `20261221_03`; production `cyberlab` vẫn `20261219_02`; runtime ports trả 200 nhưng backend process chưa expose current routes. Host RAM trống 5.50/15.19 GiB, dưới guest gate 6 GiB; không có VM running/Wazuh service. Không migration, VM/network operation, fabricated alert hoặc Git write.

**Wazuh/host recheck 2026-12-20 22:11 UTC:** tài liệu chính thức xác nhận Wazuh 4.14.11 là candidate thuộc contract 4.x hiện tại; topology Manager + Agent không có Filebeat/Indexer chưa được xác nhận hỗ trợ. Wazuh 5.0 cần Indexer credentials/certificates, không phải drop-in với collector hiện tại. Host có 5.62 GiB RAM trống, CPU trung bình 5.8%, D: còn 127.62 GiB; VMware/VirtualBox 0 VM running, không có Wazuh service. Không bật guest vì dưới 6 GiB. Chưa xác minh chữ ký package hay cài phần mềm.

**Read-only integration recheck 2026-12-20 22:30 UTC:** `cyberlab` vẫn revision `20261219_02`; bảy relation mới và `assets.group_id` chưa có; `db_migrate --verify-head` từ chối vì production thấp hơn `20261221_03`. OpenAPI runtime 8000/8011 vẫn 66 routes và thiếu reset-password/networks/history. Host free RAM 5.43 GiB, dưới guest-start gate. Chrome window activation thất bại hai lần sau refresh; chưa chạy current-source browser assertions. Không có production writes, migration, VM, network hay service changes.

**Regression/migration recheck 2026-12-20 22:39 UTC:** backend 167 passed + 13 subtests; frontend 60/60; strict typecheck, lint, Vite build (1,619 modules), Ruff, MyPy 94 files và test-only Alembic migration tới `20261221_03` PASS. Compileall mặc định bị WinError 5, external `pycache_prefix` workaround PASS. `cyberlab` không bị migrate. Git approval 17 paths chưa khớp 91 current paths; chưa stage/commit/push.

**Git ancestry review cập nhật 2026-12-21 07:48 UTC (supersedes the earlier paragraph):** approval 17-file đã được thực hiện trên `origin/feature/m07-wazuh`; không áp dụng cho diff mới. HEAD bằng `origin/main` nhưng ahead 5 commits so với M07 do merge history đã có trên main. Diff hiện tại gồm 93 paths, chưa stage/commit/push và cần review/approval riêng. Nếu duyệt, dùng branch `feature/final-live-integration`; không push HEAD vào M07, merge main, force-push hoặc rewrite history.

**Runtime/host recheck 2026-12-20 22:56 UTC:** UI and health GET returned 200; UAT origin preflight for `127.0.0.1:5174` passed without login POST. Backend OpenAPI remains at 66 old paths, so current source is not deployed. PostgreSQL Running, both hypervisor running lists empty, no Wazuh service, RAM 5.91 GiB free (guest gate unmet). No VM, service, network or production data changed.

## Tổng trạng thái

**Historical host-only snapshot 2026-12-20 21:15:41 UTC:** RAM trống 5.68/15.19 GiB; CPU trung bình 14%; D: còn 127.63 GiB; VMware/VirtualBox không có VM running, không có Wazuh service. Guest-start threshold 6 GiB chưa đạt. Git ở `feature/final-live-integration`/`2829c97818fe24d0a44c0862bfce3942f659fa77` = `origin/main`, 71 candidate paths tại snapshot đó. Wazuh signature chưa verify; không cài Gpg4win. Snapshot mới nhất ở trên.

**Supplemental review 2026-12-20 20:47 UTC:** M03 and M04–M06 remain ACCEPTED; M07–M10 and M11–M14 remain pending owner acceptance. HEAD equals `origin/main` at `2829c97818fe24d0a44c0862bfce3942f659fa77`; branch `feature/final-live-integration`; 69 candidate paths (49 tracked, 20 untracked), 0 staged. `cyberlab` remains `20261219_02`, local Alembic head `20261221_02`; production lacks four new relations. Current-source Admin network and Analyst Browser UAT slices PASS; Operator/Viewer current-source checks remain NOT RUN because the desktop was locked before browser navigation. The exact disposable schema and task-owned 5175/8012 services were cleaned; old UAT listeners were preserved. Backend 163 tests + 13 subtests; frontend 57/57 after Audit UI fix; lint/typecheck/build/Ruff/Mypy/compileall/Alembic graph PASS with one deprecation warning. PostgreSQL loopback/HBA/runtime least privilege PASS. Wazuh/guest/live event pipeline BLOCKED. Latest RAM sample: 5.25 GiB free, CPU 34%, below guest preflight 6 GiB. RC r6 is local, integrity PASS, not deployed. Secret/path scan: 408 files, 0 credential/token/private-key and 0 user/workspace-specific path matches. No production migration, real VM power/network operation, Git write or M15.

Snapshot r14 bên dưới được giữ làm lịch sử và không mô tả working tree hiện tại.

**Snapshot r14 lịch sử — 2026-12-21 local (superseded):** M00 và M03–M06 vẫn ACCEPTED. M07–M10 và M11–M14 chưa được owner nghiệm thu; guest/Wazuh thật và spoken screen-reader UAT còn BLOCKED/PENDING. Database `cyberlab` được giữ nguyên; không import SQLite hoặc tạo alert/incident/notification/simulation giả. Snapshot lúc đó đối chiếu 112 assertion rows là 97 PASS, 15 BLOCKED, 0 FAIL/NOT RUN; 29 VERIFIED, 4 IMPLEMENTED, 4 BLOCKED. Release candidate r14 và process state được mô tả tại `docs/reports/final-integration/ENVIRONMENT-SYNC-2026-12-21.md`, nhưng báo cáo đó đã được supersede như ghi ở đầu file. Trạng thái hiện tại ở supplemental review phía trên.

**Rà soát chéo 2026-12-18 23:27 UTC:** M00 và M03–M06 vẫn được nghiệm thu. M02 clean environment/tooling từng NOT RUN đã được xác minh bổ sung bằng venv Python tạm và frontend copy cô lập. Ubuntu đã được start/soft-stop theo phạm vi read-only đã duyệt; Kali VirtualBox direct start thành công, ACPI không dừng guest nên đã dùng savestate. Kali hiện `saved` (không chạy, không poweroff) và sẽ resume lần tới. Guest login không được mở; M01/M07/M08 OS facts và network isolation vẫn BLOCKED. M07–M10 live gates, migration thật, owner UAT và Git publish còn chặn; M11 chưa bắt đầu. Rà soát test evidence chuyển M09-010 và M10-003 sang VERIFIED.

- [x] **M00 — Architecture Standardization & Documentation Synchronization:** tài liệu đã được nghiệm thu và commit `5a58d48` đã push lên `feature/m00-architecture` ngày 2026-12-17; nhánh dựa trên `origin/main`, không force-push/merge.
- [x] **M01 — Infrastructure:** hoàn tất khảo sát chỉ đọc ngày 2026-12-17; báo cáo inventory chi tiết được giữ local/ignored theo quy tắc bảo vệ dữ liệu VM.
- [x] **M02 — Project Bootstrap:** hoàn tất bootstrap trên `feature/m02-bootstrap`; commit và push đã hoàn thành.
- [x] **M03 — PostgreSQL, Authentication and Access Management:** **ACCEPTED** bởi project owner ngày 2026-12-17; giữ M03 làm baseline đã duyệt cho M04–M06. Xem `docs/acceptance/M03-acceptance-report.md`.
- [x] **M04 — Hypervisor Integration — ACCEPTED 2026-12-18:** software gate VERIFIED; latest read-only smoke found 3 VMware VMs and 1 VirtualBox VM with stopped evidence; provider inventory complete. CyberLab lifecycle acceptance remains unverified. Later diagnostics started Ubuntu once for read-only inspection and directly started Kali successfully; ACPI did not stop Kali, so it is now saved and will resume next time. The app/API lifecycle path was not invoked.
- [x] **M05 — VM and Asset Management — ACCEPTED 2026-12-18:** migrations `20261217_03` and owner-approved `20261218_01` are applied to `cyberlab`; post-migration schema, all 16 table row counts and runtime least-privilege grants were verified.
- [x] **M06 — Product UI Integration and Accessibility — ACCEPTED 2026-12-18:** full-source frontend typecheck/ESLint, 26 tests, production build (1607 modules), and isolated browser asset/dashboard workflows passed. Spoken screen-reader output and real VM lifecycle remain NOT RUN for the documented tool/safety boundaries.
- [ ] **M07–M10:** software regression remains PASS; live/owner gates remain open for guest OS/resources/isolation, Wazuh source evidence, genuine event pipeline and owner UAT. Production `cyberlab` is now verified at `20261221_03`; the six newly provisioned inventory tables are empty and no fixture or fabricated security evidence was copied. M07–M10 are not owner-accepted. See `docs/reports/m07-m10/OVERNIGHT-HANDOVER.md`, `TEST-RESULTS.md` and the superseding evidence in `docs/reports/final-integration/LIVE-INTEGRATION-RESULTS.md`.
- **M07 Wazuh/package follow-up — 2026-12-20 21:07:24 UTC:** Manager is separately installable and its connector can be disabled, but Wazuh Server guidance groups Manager + Filebeat and does not explicitly confirm a supported Filebeat-free topology. APT metadata lists amd64 4.14.11-1 as 642,427,378 bytes; signed metadata/package hash verification is NOT RUN because GPG/GPGV are unavailable. Host RAM free is 5.79 GiB, below the 6 GiB guest-start preflight. Guest facts, topology, signature and workload capacity remain BLOCKED/UNKNOWN. Evidence: `docs/reports/m07-m10/M07-PROVISIONING-GATE.md`.
- **M07–M10 resource gate update:** resumed read-only sample at 15:52:33 UTC had 2.18 GiB free and 88.1% CPU mean; it did not refresh provider/service/disk state. The margin is unstable after the 15:43 reading fell below 2 GiB, so builds and full suites remain deferred.
- **M07–M10 sequential regression update:** after a fresh 4.90 GiB preflight, backend pytest passed 144 tests + 13 subtests, 1 warning, exit 0 (74.99 s). Post-run RAM was 5.42 GiB, but three brief CPU samples were 100%; no further CPU-heavy validation started.
- **CPU resource note:** at 22:23:58 UTC free RAM was 6.29 GiB; at 22:24:39 UTC total CPU remained 100% and read-only process counters identified `MsMpEng` as the highest process. No Python/pytest process remained and nothing was stopped. Defer builds/CPU-heavy checks while this continues.
- **M07–M10 final software regression rerun:** after CPU eased (Processor(_Total) 10.9–11.4% at 22:35:58–22:36:00 UTC), isolated frontend `npm ci`, full application JS/JSX typecheck, lint, 38 tests, production build (1,612 modules), and backend full pytest all passed sequentially. Backend: 144 passed + 13 subtests, 1 deprecation warning, exit 0 in 34.97 s. Post-suite RAM 6.96 GiB, CPU 2.0%; latest provider check remains read-only with no VMs running and no Wazuh Windows service. See the M07–M10 handover.

## M00 — Architecture Standardization & Documentation Synchronization

**Branch:** `feature/m00-architecture`

**Phạm vi:** Chuẩn hóa Markdown, quy tắc Git và cấu hình editor; không đổi logic/hành vi ứng dụng, API contract, database schema hay hạ tầng thật. Chỉ chuẩn hóa whitespace trong snapshot source hiện có để kiểm tra Git sạch.

### Tasks

- [x] Đọc AGENTS, README, PROMPT, PROGRESS, TASKS hiện có và toàn bộ Markdown trong docs/ cùng tài liệu topology.
- [x] Khảo sát source tree, dependency, cấu hình, Git hiện tại và môi trường.
- [x] So khớp business requirements, API contract, database schema, security, UI, operations và roadmap; ghi rõ điểm mâu thuẫn.
- [x] Định nghĩa Backend Layered Architecture và Frontend Hybrid Feature-based Architecture trong tài liệu chuẩn.
- [x] Tạo cây thư mục đích và mô tả trách nhiệm, dependency direction, domain mapping, naming convention.
- [x] Cập nhật AGENTS.md, PROMPT.md, README.md, docs/02-architecture.md, docs/05-ui.md, docs/09-roadmap.md và tài liệu legacy liên quan.
- [x] Đánh dấu hướng dẫn Wazuh push/firewall cũ là legacy; không thay đổi endpoint code hoặc cấu hình mạng.
- [x] Tạo/cập nhật `.gitignore`, `.gitattributes`, `.editorconfig` để loại secrets, DB, log và file lab cục bộ khỏi staging mặc định.
- [x] Cập nhật quy tắc milestone branches, Conventional Commits, review/staging và không rewrite/merge trước nghiệm thu.
- [x] Hoàn tất kiểm tra liên kết, milestone IDs, đường dẫn và tham chiếu kiến trúc trên toàn bộ tài liệu.
- [x] Trước publication, xác nhận `origin/main` là commit khởi tạo `d3ad9c0`; sau đó GitHub tạo merge commit PR #1 `b380e58` với M00 làm parent. Lịch sử được giữ nguyên.
- [x] Cài GitHub CLI 2.106.1 theo user scope và hoàn tất GitHub device login; không ghi credential vào tài liệu.
- [x] Rà soát 67 file M00 không bị ignore (loại báo cáo M01 khỏi commit dự kiến); không tìm thấy private-key marker hoặc token prefix phổ biến. Xác nhận database và file cấu hình VM local được ignore.
- [x] Loại bỏ absolute path/VM UUID khỏi tài liệu chia sẻ và mẫu môi trường; bổ sung ignore cho VM config/disk/state files.
- [x] Cập nhật AGENTS.md, PROMPT.md và tài liệu dự án để áp dụng Git Workflow tự động cho các milestone tiếp theo.
- [x] Tạo `docs/development/technical-debt.md`, ghi TD-001–TD-004 và gán milestone xử lý; phân loại riêng PASS, FAIL, BLOCKED và NOT RUN.
- [x] Ghi Git identity cục bộ, đặt `feature/m00-architecture` trực tiếp trên `origin/main`, stage và rà soát 67 file M00; giữ `infrastructure/assessment.md` ở trạng thái local.
- [x] Commit và push `feature/m00-architecture` không force; xác minh M00 commits `5a58d48`/`b89de8e` trên remote.
- [x] Cập nhật CHANGELOG.md và ghi kết quả thật vào PROGRESS.md.

### Tiêu chí nghiệm thu

- [x] Cây cấu trúc Backend/Frontend khớp master prompt; không tạo hàng loạt thư mục/file source rỗng.
- [x] Tài liệu chỉ có một target architecture; source MVP cũ được ghi là trạng thái hiện tại, không phải phương án đích.
- [x] API contract `docs/04-api.md`, database schema `docs/03-database.md` và toàn bộ business scope `docs/01-product.md` được giữ nguyên.
- [x] Roadmap có M00–M14, mỗi milestone có tasks/exit criteria/dependency phù hợp và trạng thái chưa hoàn thành cho tới khi có bằng chứng.
- [x] Các xung đột topology Metasploitable2 và Wazuh push/pull được ghi rõ, không tự ý đổi địa chỉ hay cấu hình.
- [x] Markdown links và tham chiếu tài liệu kiểm tra được; Git hygiene files loại đúng local secrets/data.
- [x] Không đổi logic/hành vi ứng dụng, DB, API hoặc hạ tầng từ M00; source hiện có chỉ được chuẩn hóa whitespace cuối file.
- [x] Test/lint/type/build liên quan được ghi PASS/FAIL/BLOCKED/NOT RUN trung thực; docs validation có kết quả thực tế.
- [x] Remote history được kiểm tra; agent không force-push, rewrite hoặc merge vào `main`. PR #1 merge commit do GitHub ghi nhận có chứa feature M00.
- [x] Rà soát lại ancestry sau khi GitHub tạo merge commit PR #1 `b380e58`; feature M00 là parent branch trong lịch sử đó. Fast-forward local branch không tạo merge commit hoặc viết lại lịch sử.
- [x] Có commit M00 trên `feature/m00-architecture` dựa trên remote main và push thành công để nghiệm thu trên GitHub.

## M01 — Infrastructure

**Branch:** `feature/m01-infrastructure`
**Trạng thái:** hoàn tất khảo sát chỉ đọc ngày 2026-12-17. Báo cáo chi tiết `infrastructure/assessment.md` là local/ignored vì chứa inventory host/VM; không đưa inventory cục bộ lên Git.

- [x] Lập inventory host/hypervisor/VM và ghi nguồn, thời điểm, trạng thái xác minh trong báo cáo local.
- [x] Đối chiếu IP, virtual switch, adapter và tài nguyên theo quan sát read-only.
- [x] Tách thông tin user-provided/configured khỏi thông tin guest đã xác minh; giữ guest facts là `unverified` nếu chưa đọc trực tiếp.
- [x] Ghi hiện trạng connectivity/isolation và giới hạn; không thay đổi mạng hay VM.

**Tiêu chí nghiệm thu:** có bảng inventory/evidence trong báo cáo local; guest facts chưa xác minh được gắn `unverified`; topology conflict được giữ mở để người dùng quyết định trước M08; không có thay đổi hạ tầng.

## M02 — Project Bootstrap

**Branch:** `feature/m02-bootstrap`

- [x] Tạo quy trình chạy backend/frontend riêng, environment samples riêng và tài liệu setup Windows.
- [x] Xác minh Python 3.14.3/FastAPI/Pydantic/Uvicorn và Node/npm hiện có; không cài hoặc cập nhật dependency.
- [x] Thêm Health API công khai `GET /api/v1/health`, response chỉ `{ "status": "ok" }`.
- [x] Khóa backend/Vite vào loopback; validate host/port trước listen; proxy chỉ tới backend local.
- [x] Thêm và chạy test cho config/health.
- [ ] Kiểm tra setup từ môi trường sạch: **NOT RUN** vì không cài dependency trong M02.
- [x] Xử lý TD-001; thêm automated backend tests cho TD-003; kiểm tra compileall và ghi workaround cho TD-004.
- [x] Thực hiện read-only Wazuh OS/version compatibility research từ tài liệu chính thức và ghi conflict cần quyết định trước M07.

**Tiêu chí nghiệm thu:** hướng dẫn tái lập môi trường riêng đã có; test health trả 200 trên loopback; host sai bị từ chối; backend tests/frontend build PASS; compileall PASS khi cache được chuyển tới `.cache` (lệnh mặc định bị BLOCKED bởi WinError 5); không cài dependency hoặc thao tác VM/mạng. Kiểm tra cài đặt clean-room chưa chạy.

## M03 — Database and Authentication

**Branch:** `feature/m03-authentication`

- [x] Kiểm kê source hiện tại và phân biệt bootstrap M02, code legacy, code M03 mới, runtime hoạt động và phần chưa triển khai.
- [x] Thêm PostgreSQL schema/migration, SQLAlchemy 2.0, Psycopg 3, repositories/services, Pydantic schemas; runtime DB URL bị giới hạn loopback.
- [x] Chuyển runtime persistence khỏi SQLite; tạo importer SQLite read-only, dry-run mặc định, chỉ ghi vào database tên `_test`; không migrate database local thật.
- [x] Thêm bootstrap admin tương tác, Argon2id, session hash/expiry/revocation, CSRF/Origin, rate limit và audit authentication.
- [x] Thêm login/logout/protected routes, dashboard API, user CRUD, role-permission management, profile/password change và audit API.
- [x] Tích hợp Login, app shell, protected navigation, Overview, Users, Roles, Profile và Audit Logs với API thật; không seed dữ liệu demo.
- [x] Tắt VM lifecycle action giả; dashboard ghi rõ trạng thái VM là snapshot lưu trong DB, có thể stale.
- [x] Thêm backend unit tests, frontend API client tests và PostgreSQL integration suite chạy trên schema PostgreSQL cô lập.
- [x] Xác minh PostgreSQL 18.7 service, `listen_addresses`, `pg_hba.conf`, cổng và listener runtime; chỉ `127.0.0.1:5432`/`[::1]:5432`, không cần restart.
- [x] Tạo script provisioning local có prompt mật khẩu ẩn, chỉ tạo DB thiếu, giữ nguyên DB hiện hữu, tạo role non-superuser và ghi `.env` ignored; người dùng đã chạy thành công.
- [x] Tạo `cyberlab`, `cyberlab_test` và role `cyberlab_app` non-superuser; cả hai URL được xác minh kết nối bằng role không phải superuser.
- [x] Thêm migration `20261217_02` cấp quyền runtime theo bảng và script chuyển database hiện hữu sang owner `cyberlab_migrator` mà không drop/recreate hay đổi row data.
- [x] Sửa **BUG-M03-001**: bỏ revision hardcode, xác minh one-head linear upgrade path bằng Alembic graph; thêm test empty schema, v01→head, head idempotence, unknown/incompatible states, missing runtime role, data preservation, role grants/ownership và unsupported branches.
- [x] Tách `TEST_MIGRATION_DATABASE_URL` khỏi runtime URL; regression và integration tests chạy migrations bằng role riêng, gọi API test bằng runtime role trong schema cô lập.
- [x] Chạy migration lifecycle upgrade/downgrade/upgrade và PostgreSQL integration tests trong schema riêng trên `cyberlab_test`; 27 tests + 13 subtests PASS.
- [x] Nâng `cyberlab` từ `20261217_01` lên `20261217_02` sau khi regression suite PASS; lần chạy lại đạt no-op. Row counts trước/sau: 2 users, 11 audit rows, 0 legacy rows.
- [x] Xác minh app runtime không có quyền DDL/ownership/membership và chỉ SELECT/INSERT audit; startup guard PASS.
- [x] Kiểm thử SQLite importer trên bản sao trong `cyberlab_test`; counts và toàn bộ giá trị khớp, hash SQLite nguồn không đổi; không import vào `cyberlab`.
- [x] Khởi động API/UI; Health API trả HTTP 200 và trang Login đã mở trên browser.
- [x] Tạo first Admin qua prompt ẩn; người dùng đăng nhập thành công trên browser.
- [x] Browser: login, session persistence sau reload, Dashboard, Users listing, Roles matrix, Profile và Audit Logs tải dữ liệu PostgreSQL thật.
- [x] Browser: tạo, cập nhật và vô hiệu hóa tài khoản UI test; tài khoản được để disabled trong `cyberlab`, audit trail được giữ lại.
- [x] Browser: đổi quyền `viewer alerts:triage`, lưu và khôi phục quyền ban đầu; Audit Logs ghi nhận cả hai lần lưu.
- [x] Browser: logout quay về Login; mở trực tiếp `/profile` khi đã logout được chuyển về Login.
- [x] Browser Audit Logs trước acceptance review xác nhận bootstrap/login, user create/update/disable và role permission update; không ghi password/session token.
- [x] M03 bổ sung ESLint cho frontend và Ruff/Mypy cho backend; tại M03 chưa có TypeScript type-check vì frontend là JavaScript/JSX. M06 bổ sung strict TypeScript checkJs cho toàn bộ production JS/JSX source.
- [x] Thêm integration cases cho rate limiting, cookie flags, invalid credentials, Origin/CSRF, validation, self/last-admin protections, duplicate usernames, RBAC và session revocation.
- [ ] Browser automation final check sau hardening — **BLOCKED** do Chrome window activation thất bại hai lần; đây là trạng thái bài kiểm thử lịch sử, không phải trạng thái nghiệm thu milestone. Project owner sau đó đã nghiệm thu M03 ngày 2026-12-17; không lặp lại full M03 review.
- [x] Final staged/diff/secret review PASS; commit `5c10f7a4871d7d4e9c7d060142cd8b6e287e875a` đã push fast-forward lên `feature/m03-authentication`, remote hash đã xác minh.
- [x] Lịch sử branch M03 trước acceptance work đã commit/push; không force-push/merge main.

**Trạng thái nghiệm thu:** Project owner đã xác nhận M03 **ACCEPTED** ngày 2026-12-17. Việc áp dụng migration `20261217_03` được phê duyệt riêng sau đó; không thay đổi hay mở lại tiêu chí nghiệm thu M03.

## M04 — Hypervisor Integration

**Branch:** `feature/m04-hypervisors`

- [x] Typed adapter interfaces; fake VMware/VirtualBox contracts and state normalization.
- [x] Fixed argv, shell disabled, allowlisted executable, bounded timeout/output and per-VM action locking.
- [x] VMware state is evidence-based: listed VMs are running; a validated `.vmss` marker indicates suspended; clean validated VMX directories without lock/suspend markers support stopped; ambiguous cases remain unknown.
- [x] Authenticated read-only discovery API and protected/audited lifecycle service; provider status is displayed in the M06 VM page.
- [x] Full automated M03 regression, lint/type-check and read-only host detection; configured executable paths are local/ignored.
- [x] Latest real-provider read-only smoke after BUG-M04-002: VMware detected with three complete VMX observations, all three `stopped` with validated clean-directory evidence; VirtualBox detected with one `stopped` VM. Direct absolute-path CLI checks found zero running VMs for both providers. No names, IDs or paths were emitted; no lifecycle command ran.
- [x] Historical pre-migration checkpoint: isolated authenticated browser refresh against a temporary schema in `cyberlab_test` displayed both available providers and four host-discovered VMs, all stopped. At that checkpoint `cyberlab` was still at `20261217_03`; the later separately approved `20261218_01` migration is applied and verified below. No application-database write occurred during that earlier checkpoint.
- [ ] Real VM lifecycle acceptance — **NOT RUN**; no VM action was run. Operator review against a disposable VM remains a separate gate.
- [x] **BUG-M04-002:** corrected evidence-based VMware state detection, Start/Resume GUI mode, UI explanations, and asset-independent action availability. Regression tests and isolated browser refresh pass; latest read-only smoke found all 3 VMware records stopped from validated evidence. No real VM state changed. M04 was accepted by the project owner on 2026-12-18.
- [x] Final Git workflow: M04–M06 implementation committed as `9f5748601d6a1ca98c9ce15de5bffd21316d55a8` and pushed to `feature/m04-hypervisors`; `git ls-remote` confirmed the same remote hash. No merge, force-push, tag or history rewrite.

**Tiêu chí nghiệm thu:** fake tests cho kết quả/lỗi/timeout pass; input path/identifier nguy hiểm bị chặn; không có live VM action; trạng thái không biết được giữ unknown.

## M05 — VM and Asset Management

**Branch:** `feature/m05-vm-management`

- [x] PostgreSQL VM/provider observations, metadata, assets CRUD/archive, explicit one-to-one mapping and audit.
- [x] Durable lifecycle jobs with idempotency, per-VM serialization, authorization/freshness rechecked at CLI dispatch after provider discovery, bounded worker leases and uncertain/no-replay recovery.
- [x] Isolated migration, data preservation, runtime grants, API validation/pagination, audit and RBAC tested with a distinct non-superuser runtime role.
- [x] Latest full backend regression after local migration-credential rotation: 100 passed, 0 failed/skipped, 13 passing subtests, one Starlette/httpx deprecation warning. Regression covers dispatch-time permission revocation, migration safety, asset linking, data integrity and audit.
- [x] Apply migrations to existing `cyberlab` — separate owner approvals and verified local backups; upgraded `20261217_02 -> 20261217_03 -> 20261218_01`, re-ran at head idempotently, and verified runtime least-privilege grants and existing row counts.

**Tiêu chí nghiệm thu:** contract `docs/04-api.md` được tuân thủ; action không trả thành công giả; conflict/404/422 đúng; audit đầy đủ.

## M06 — Product UI Integration and Accessibility

**Branch:** feature/m06-frontend

- [x] Reuse the existing React/Vite app; API-backed VM/provider, asset, jobs and audit pages are connected to the real API client and existing auth/RBAC shell.
- [x] Same-origin client covers session cookies, CSRF, safe errors, timeout and cancellation without mutation retries.
- [x] Frontend automated tests: 26 passed; isolated `npm ci` from the unchanged lockfile; full-source ESLint, strict JS/JSX TypeScript check (all production source, tests run separately), and 1607-module production build PASS.
- [x] Isolated browser acceptance exercised login, dashboard counts, provider refresh, create-from-VM, Asset details, unlink cancellation (association retained), Asset list and audit. Prior isolated runs cover CRUD/archive/duplicate rejection, fake-job outcomes, route normalization and 390 px keyboard behavior. No real VM action ran.
- [x] Fixed stale raw provider state after successful job completion; targeted PostgreSQL regression and browser recheck PASS.
- [x] Automated confirmation dispatch/cancel, duplicate-write suppression, polling overlap/abort/timer cleanup, session-expiry notification, JobsPage effect-cleanup contract and browser AX/keyboard assertions — PASS. Actual spoken screen-reader/native-dialog announcements are NOT RUN because no suitable audio-input tool is available; this check is conditional under the current user instruction. Details are in `docs/reports/overnight/M06-ACCEPTANCE.md`.
- [x] `npm ci` — isolated lockfile install passed (180 packages, 181 audited, 0 vulnerabilities); after correcting the local generated-dependency ACL, repo-local `npm ci --prefix frontend --no-audit --no-fund` also passed with 180 packages and no lockfile changes. Recovery and live startup evidence are in `docs/reports/overnight/RECOVERY-LOG.md` and `TEST-RESULTS.md`.
- [ ] Actual screen-reader speech/native-dialog announcement — NOT RUN (conditional); Narrator is installed, but audio capture is unsupported in this model session. No human intervention is required for the software gate. Optional manual review procedure is documented in the acceptance report.
- [x] Apply M05 migrations to existing cyberlab — PASS after separate owner approvals and verified local backups; final revision `20261218_01`; no SQLite import.
- [ ] CyberLab real VM lifecycle acceptance — NOT RUN. Direct VBoxManage Kali start succeeded, but ACPI did not stop it and a saved state was used for safe cleanup. The app/API job workflow was not invoked; the guest resumes from saved state on its next start.

**Tiêu chí nghiệm thu:** end-to-end UI/API workflows, automated checks and accessibility/manual review; project owner accepted M04–M06 on 2026-12-18. Migrations `20261217_03` and `20261218_01` are deployed to `cyberlab`. Spoken screen-reader output and real VM lifecycle remain NOT RUN; real SQLite import also remains NOT RUN and requires separate approval. These limitations do not revoke the recorded milestone acceptance.

## Supplemental M04–M06 enhancements

- [x] **ENH-M05-M06-001:** explicit VM–Asset create/link/unlink/details flows, nullable guest/resource data, atomic linking, one-to-one/RBAC/audit enforcement and migration `20261218_01` verified in isolated PostgreSQL schemas and applied to `cyberlab` after approval. All 16 table counts were preserved. Write-flow browser verification used a disposable test schema; the subsequent live authenticated Dashboard and Host Resources pages were checked read-only. Four VMs lack configured capacity metadata and are shown as Unknown. Bulk registration is deferred.
- [x] **ENH-M04-M06-002:** dashboard, VM inventory and Host Resources use canonical PostgreSQL inventory; missing resource metadata stays unknown; uncertain jobs get read-only reconciliation without replay; alerts/network/audit UX and responsive/keyboard safeguards reviewed. Latest safe backend/frontend suites and host smoke pass.
- [x] **Owner acceptance:** project owner accepted M04–M06 on 2026-12-18. Real VM power changes and real SQLite import remain NOT RUN under their separate approval boundaries. M07 had not started at the time of this acceptance; the owner later authorized the combined M07–M10 goal tracked below.

## M07 — Wazuh Deployment

**Branch:** `feature/m07-wazuh`

- [x] Nghiên cứu release/OS/dependency từ tài liệu chính thức; ghi rõ Wazuh 5.0 yêu cầu Indexer credential/cert và tối thiểu 8 GB RAM/4 CPU cho Manager.
- [x] Đo host Windows 16 GB và ghi dung lượng trống thực tế; phương án Wazuh Manager trên host/guest hiện có không đạt headroom an toàn.
- [x] Thêm cấu hình read-only Wazuh, TLS CA, SSH pinned host key, timeout/bounds; collector tắt mặc định, không có credential mẫu.
- [x] Tạo runbook/approval bundle; không cài Manager/Indexer, không thay đổi VM hoặc firewall.
- [x] PCIe recovery + official Ubuntu Server 24.04.5 installer boot on dedicated `dedicated Wazuh VM`; exact settings/log confirm 4096 MiB/2 vCPU, NAT + VMnet1. Post-start host free RAM stayed 4.84/4.82/4.67 GiB.
- [x] Guest facts and storage verified by owner-provided read-only output: Ubuntu Server 24.04.5 amd64, 2 vCPU/3.8 GiB, NAT + VMnet1, no bridge, 55 GiB root LV, 48,322,830,336 bytes free; host-only SSH pin matches. NAT egress remains enabled, so this is not full egress isolation.
- [x] Prepare local fail-closed Manager/API/SFTP bootstrap; SFTP reader uses a dedicated host key pin, host-only source restriction, chroot and read-only bind mount while preserving `/var/ossec/logs/alerts`. Regression: 20/20 unit tests PASS; PowerShell parse, Bash syntax, and non-mutating local preflight PASS.
- [ ] Live Manager/health gate: **BLOCKED on interactive guest authentication** — host-only TCP/22 is reachable and TCP/55000 is closed; key-only authentication is rejected. The reviewed script can prompt for guest SSH/sudo credentials without putting them in command arguments, but no credential was used from chat and no guest mutation was run.
- [ ] Live API least-privilege gate: **NOT RUN** — the local API gateway denies unapproved paths in unit tests, but a dedicated Wazuh Collector API user/password and live positive/negative authorization checks have not been provisioned.

**Trạng thái M07:** software integration VERIFIED; local bootstrap preflight PASS; live deployment, Collector authorization, genuine event and owner acceptance PENDING/BLOCKED. Xem `docs/reports/m07-m10/M07-ACCEPTANCE.md`.

## M08 — Security Agent and Lab

**Branch:** `feature/m08-security-lab`

- [ ] Topology Metasploitable2 và isolation end-to-end: **BLOCKED** — sơ đồ/topology có mâu thuẫn; không đổi network hoặc VM.
- [x] Có kế hoạch enrollment và hướng dẫn an toàn; không tự cài agent.
- [x] PostgreSQL agent inventory, manager namespace, upsert/status, asset mapping, RBAC và UI đã triển khai, kiểm thử trong schema cô lập.
- [ ] Agent thật và benign event có timestamp/source evidence: **BLOCKED** — Windows 11 Pro x64 host (build 26300) is selected as the separate endpoint; official Wazuh Agent 4.14.11-1 MSI was downloaded and Authenticode/SHA-512 verified but not installed. Wait for Manager on a verified VMnet1 address; scope FIM to a dedicated test directory and use no other VM.

**Trạng thái M08:** software slice VERIFIED; live proof và owner acceptance PENDING/BLOCKED. Xem `docs/reports/m07-m10/M08-ACCEPTANCE.md`.

## M09 — Security Alert Management

**Branch:** `feature/m09-security-alerts`

- [x] Collector host-initiated read-only với CA/pinned host key, least privilege, bounded polling/backoff.
- [x] PostgreSQL checkpoint, partial-line/rotation handling, quarantine metadata, size caps, stable dedup và atomic transaction.
- [x] Normalized alert API, pagination/filter/triage/RBAC; raw source evidence immutable và không lộ viewer.
- [x] Fake/test records chạy riêng trong `cyberlab_test`; không ghi fixture vào `cyberlab`.
- [x] Idempotency, rollback, recovery, parser/permission regression đã chạy.
- [ ] Real alert ingestion/manager restart evidence: **BLOCKED** — source/DB write approval còn PENDING.

**Trạng thái M09:** software slice VERIFIED; live ingestion và owner acceptance PENDING/BLOCKED. Xem `docs/reports/m07-m10/M09-ACCEPTANCE.md`.

## M10 — Incident and Policy Management

**Branch:** `feature/m10-incidents-policies`

- [x] Incident CRUD/metadata, alert link, assignment, comments, history và state transitions.
- [x] Policy threshold, idempotent auto-incident and durable notification intent (không có M11 delivery).
- [x] Analyst/admin writes, viewer safe summary, operator triage denial; audit/transaction controls.
- [x] PostgreSQL transition/duplicate/concurrency/rollback/RBAC regression tests.
- [ ] Genuine alert-to-incident owner UAT: **BLOCKED** — requires approved live source and data-writing scope.

**Trạng thái M10:** software slice VERIFIED; live end-to-end and owner acceptance PENDING/BLOCKED. Xem `docs/reports/m07-m10/M10-ACCEPTANCE.md`.

## M11 — Real-time Notifications

**Branch:** `feature/m11-notifications`

- [x] Persist notification theo user/read state/preferences; runtime chỉ có quyền cột cần thiết.
- [x] Authenticated same-origin WebSocket; Origin validation; broadcast sau commit.
- [x] Reconnect/backoff và REST reconciliation; shared frontend connection manager.
- [x] Isolated PostgreSQL tests quyền sở hữu, duplicate events, reconnect và commit ordering.
- [ ] Live alert-to-toast và owner recipient decision: **BLOCKED** — không có Wazuh service/source hoặc event thật.

**Trạng thái:** software 8 VERIFIED / 1 IMPLEMENTED; M11-010 live BLOCKED. Fixture delivery được đo riêng; không được coi là Wazuh SLA. Owner PENDING.

## M12 — System Integration

**Branch:** `feature/m12-system-integration`

- [x] Tích hợp các trang Dashboard, security/incident/policy, notifications, simulations và reports với API thật.
- [x] Filters, loading/error/empty/authorization states theo API contracts; server-side RBAC.
- [x] CSV allowlist, permission checks, 5,000-row cap, formula escaping và audit.
- [x] Simulation chỉ lưu metadata; correlation thủ công/được xác nhận, không điều khiển VM hay chạy lệnh.
- [ ] Browser visual/accessibility, keyboard/dialog và tải file thực tế: **PARTIAL** — Incognito UAT xác minh đủ bốn role, role matrix, sampled UI/API RBAC, CSV, notification empty state, session persistence, metadata-only simulation, Admin last-admin guard, form validation, duplicate-submit, disable/enable và viewport 390 CSS px trên 16 routes trong schema test. Keyboard traversal khớp 282 điểm focus trên 16 routes, menu/notification focus PASS; spoken screen-reader output còn NOT RUN. Current-source login regression đã sửa; browser smoke xác nhận đăng nhập điều hướng ngay tới Dashboard. Frontend rerun 61/61 tests, lint, typecheck và build PASS. Xem `docs/reports/m11-m14/BROWSER-UAT.md`.

**Trạng thái:** software 6 VERIFIED / 5 IMPLEMENTED / 1 BLOCKED. API PostgreSQL integration, frontend regression và một phần browser UAT PASS; full owner/browser acceptance còn pending. Xem `docs/reports/m11-m14/OWNER-UAT.md`. Owner PENDING.

## M13 — Testing and Optimization

**Branch:** `feature/m13-testing`

- [x] Chạy full backend/frontend suites, typecheck, lint, build; sửa lỗi type errors và npm workspace lock.
- [x] Review database role grants, API authorization, secret scan, CSV safety và limits; không phát hiện P0 software defect còn mở.
- [x] Đo 30 mẫu alert API trong test DB và 10 mẫu notification fixture commit-to-WebSocket; CPU/RAM pre/post được ghi riêng.
- [ ] Live evidence L01–L04: **BLOCKED** do chưa có guest/source/Wazuh hoặc owner-approved event.

**Trạng thái:** 7 ticket VERIFIED; M13-007 live-only BLOCKED. Owner PENDING.

## M14 — Final Delivery

**Branch:** `feature/m14-final-delivery`

- [x] Cập nhật setup/troubleshooting, kiến trúc, security, demo/report và hướng dẫn tiếng Việt.
- [x] Backup `cyberlab` được xác minh; isolated restore round-trip và API read trên schema tạm PASS.
- [x] Quét thay đổi source/docs; không staged files, không potential secret hits; release package chỉ gồm repo files được allowlist.
- [x] Chuẩn bị kế hoạch đồng bộ/rollback; chưa stage/commit/push vì chưa có phê duyệt Git cho chính xác diff hiện tại.
- [ ] Owner sign-off và live delivery M14-007: **BLOCKED/PENDING**; không merge main hoặc tạo tag.

**Trạng thái:** software 6 VERIFIED / 1 IMPLEMENTED / 0 BLOCKED theo ticket backlog; M14-007 live BLOCKED, owner PENDING. Candidate archive/manifest, isolated install/build/preview và URL runtime lịch sử tại `docs/reports/m11-m14/HANDOVER.md`; current source/runtime gap tại `docs/reports/final-integration/FINAL-ACCEPTANCE-REPORT.md`.

## Quy tắc cập nhật trạng thái

- Chỉ milestone hiện tại được chuyển sang `in progress`.
- Check task/exit criterion chỉ khi có bằng chứng; ghi PASS/FAIL/NOT RUN thực tế.
- Kết thúc milestone: cập nhật PROGRESS.md và CHANGELOG.md, báo blocker/manual steps, rồi dừng chờ nghiệm thu.
- Không stage secrets/local inventory; không push/merge milestone chưa được duyệt.

## Wazuh live bootstrap — cập nhật 2026-12-22 03:19 UTC

- [x] Sửa Windows PowerShell 5.1 empty-argument handling khi kiểm tra cặp SSH key; no-apply local preflight PASS.
- [x] Regression suite Wazuh bootstrap **20/20 PASS**; PowerShell/Bash/Python syntax và `git diff --check` PASS.
- [ ] Guest pinned-key bootstrap, Manager service, gateway, SFTP/Collector RBAC, Agent enrollment và genuine FIM flow: **BLOCKED/NOT RUN** — guest chưa chấp nhận public key; chưa có authenticated SSH session. Yêu cầu tiếp tục chính xác qua interactive password bootstrap rồi sudo prompt khi có kênh nhập tương tác an toàn.
- [ ] Browser/owner live acceptance: **PENDING**; không coi các unit tests là live evidence.

### Guest-only read-only follow-up — 2026-12-22 04:49 UTC

This supersedes the earlier checklist line saying the pinned key had not been accepted.

- **PASS:** pinned key-only SSH and guest inventory; Ubuntu Server 24.04.5 x86_64; 3.20 GB available RAM and 46.48 GB root/`/var/ossec` free.
- **PASS:** Wazuh Manager and `cyberlab-wazuh-api-gateway` services active; Manager 4.14.11-1 installed; internal agent `000:active`.
- **PASS (socket binding):** 1514 and 55000 on VMnet1, 55001 loopback; 1515 not listening. **NOT RUN:** current UFW rules because sudo authentication is unavailable noninteractively; earlier privileged evidence remains the policy baseline.
- **BLOCKED:** Windows endpoint Agent still needs Windows Administrator elevation; real FIM → production ingestion remains disabled pending scoped approval. No guest, network or DB mutation.

### Host-only reachability recheck — 2026-12-22 04:54 UTC

- **PASS:** host-only TCP/22 and 55000 reachable. 1514/1515/55001 do not respond from Windows; no enrollment endpoint is exposed.
- **NOT RUN:** privileged FIM config read requires guest sudo. No file, config, service or firewall was changed.

## Wazuh timestamp recovery and genuine UAT — 2026-12-22 05:44 UTC

- Fixed a live integration defect: Wazuh Manager's built-in agent `000` can return year-9999 `lastKeepAlive`; parser now maps this sentinel to unknown and catches timezone conversion overflow. Added a regression test.
- **PASS:** `pytest tests\test_wazuh_parser.py tests\test_m07_security_postgres.py -q` — **59 passed**, one pre-existing Starlette/httpx deprecation warning. Ruff and `py_compile` passed.
- **PASS — isolated live UAT:** genuine FIM alert 562/rule 554 was collected from Manager 4.14.11-1 and verified through Dashboard, detail, incident, notification, auto-create audit and both CSV APIs. Only `cyberlab_test` schema `m12_test_164f760d21a644baa506437ee4b6ab8a` was written; production `cyberlab` remained unchanged.
- **PASS:** disabled the test policy, removed only the known test file, restored and hash-verified the original Manager config, confirmed Manager active and the restricted listeners, then stopped current-source UAT 8012/5175.
- **BLOCKED:** separate Windows Agent still requires elevated Windows Administrator installation and a scoped host-only enrollment/transport allowlist. Production event ingestion is not enabled. `M08-006` remains blocked because manager agent `000` is not a separately enrolled endpoint.
- **NOT RUN:** spoken screen-reader output, live VM lifecycle and M07–M14 owner acceptance. M03–M06 remain `ACCEPTED`; no M15.
- Host sample at 05:44 UTC: 3.11/15.19 GiB free, CPU mean 3.8% across five one-second samples, D: 112.66 GiB free. Production health checks returned 200; read-only Alembic verification says `cyberlab` is at `20261221_03`. No production migration, source restart, network change or Git write.

### Runtime source sync — 2026-12-22 05:58 UTC

- [x] Controlled restart đúng backend/frontend CyberLab đã được owner phê duyệt: project `scripts\stop.ps1` rồi `scripts\start.ps1`; chỉ dừng PID đã ghi nhận của app, không đụng UAT cũ.
- [x] Sau restart: 5173/8000 và 5174/8011 trả HTTP 200; tất cả bind `127.0.0.1`; OpenAPI production 200; startup guard xác nhận runtime least privilege và DB `cyberlab`; Alembic verify-head vẫn `20261221_03`.
- [x] Xác minh `CYBERLAB_SECURITY_COLLECTOR_ENABLED=false`; không ingest production, chạy migration, đổi mạng hoặc khởi động VM. UAT tạm 5175/8012 vẫn dừng.
- [ ] BLOCKED: Agent riêng trên Windows cần quyền Administrator và phê duyệt phạm vi port/enrollment host-only. Production event chain cần phê duyệt một lần ghi event thật vào `cyberlab`.
- [ ] NOT RUN: VM lifecycle thật và phát âm thanh screen-reader. Runtime đã nạp working tree mới nhưng 42 file còn unstaged/uncommitted; chưa có checkpoint phát hành mới hoặc owner acceptance.

### UAT process cleanup check — 2026-12-22 06:01 UTC

- Identified the old UAT frontend PID 10744 and backend listener PID 16428 as repository-managed; backend listener is a child of the PID recorded in `logs\uat\backend.pid`.
- Attempted one guarded stop of exactly those verified UAT processes. Host process-control policy rejected the command before execution. No UAT process stopped; read-only recheck confirms only ports 5174/8011 remain listening. Production 5173/8000 was not targeted. Test data in `cyberlab_test` was retained.
- **BLOCKED:** release of the older UAT processes requires an owner-run authorized stop or a later execution environment that permits terminating those exact verified project PIDs.

### Wazuh upstream version recheck — 2026-12-22 06:06 UTC

- **PASS:** official release sources confirmed 4.14.12 (2026-12-21) and 5.0.0 (2026-12-15). The installed, signed 4.14.11-1 build remains the user-selected candidate but is one patch behind the 4.x line.
- 4.14.12 package signature and Collector regression are **NOT RUN** and no package changed. 5.0 requires an Indexer-backed new deployment and a larger Manager resource profile, so no 5.x migration or extra service was started. See `docs/reports/m07-m10/M07-PROVISIONING-GATE.md` for source references and safe upgrade criteria.

### Read-only infrastructure and firewall verification — 2026-12-22 06:18 UTC

- [x] Pinned SSH identity and host-key alias verified. Guest facts: Ubuntu Server 24.04.5 amd64, 2 vCPU/4 GiB, about 3.02 GiB available RAM, 46.46 GB free on `/var/ossec`; Manager 4.14.11-1 and API gateway active.
- [x] Read-only VMX, guest routes and UFW checked. Guest has NAT + VMnet1, no bridge, NAT default route/egress. UFW is active, inbound default deny/outbound allow, with host-only TCP/22 and TCP/55000 allowed only from the Windows VMnet1 host.
- [x] Host TCP probes: VMnet1 22/55000 reachable; VMnet8/NAT 22/55000 blocked; 1514 filtered; 1515 unavailable. No port rule changed.
- [x] Production API/UI 8000/5173 and older UAT API/UI 8011/5174 each returned HTTP 200. No request performed a write.
- [ ] BLOCKED: Windows Agent still requires elevated Administrator PowerShell. Keep 1514 filtered and 1515 absent until endpoint install is ready and its host-only enrollment plan is scoped.
- [ ] NOT RUN: production Collector event, live VM lifecycle, and actual screen-reader speech. Isolated genuine FIM chain and recorded browser flows are not repeated or reclassified.
- Host snapshot: 2.82 GiB available RAM, 21% CPU sample, D: 112.66 GiB free. No extra VM, build, database change, service restart, firewall change or Git operation.

### Browser target availability — 2026-12-22 06:31 UTC

- [x] Computer Use app/window enumeration and loopback listener check completed read-only. No browser window was available; 5175/8012 are stopped, while production 5173/8000 and older UAT 5174/8011 remain active.
- Previous current-source role/session/CSV/simulation evidence from 8012/5175 remains valid for those assertions. This check did not repeat it or use the owner browser profile.
- [ ] BLOCKED/NOT RUN: remaining current-source M12-012 T02/T03 assertions need an isolated targetable browser; spoken screen-reader output still requires suitable audio input or an owner listening check.
## Trạng thái live mới nhất — 2026-12-22 15:27 UTC

- **PASS:** đúng một VM `dedicated Wazuh VM` đang chạy qua VMware; `wazuh-manager 4.14.11-1` và `cyberlab-wazuh-api-gateway.service` đều `active`. Manager listener 1514 và gateway 55000 nằm trên host-only interface; API nội bộ 55001 chỉ loopback. TCP/1515 chưa lắng nghe và host chưa kết nối được 1514 do guest firewall.
- **PASS:** UAT cô lập hiện chạy tại `http://127.0.0.1:5175` / backend `127.0.0.1:8012`, guard xác nhận schema riêng trong `cyberlab_test`, revision `20261221_03`, collector disabled. Production listeners `5173/8000` không chạy trong ảnh chụp hiện tại; không có production DB write.
- **PASS:** Browser UAT current-source đã xác nhận login/redirect, session persistence, role navigation/denials cho Admin, Analyst, Operator, Viewer, Reports/CSV và notification empty state. Lỗi redirect sau login từ `/login` đã sửa; frontend 62/62 tests, lint, typecheck, production build pass; backend Wazuh parser 30 tests pass; Wazuh provisioning/security helper suite 30 tests pass.
- **BLOCKED:** Windows Agent chưa cài. MSI 4.14.11-1 đã có Authenticode `Valid`; PowerShell hiện không elevated. Guest sudo không khả dụng cho SSH key session, TCP/1515 vắng và 1514 bị lọc; cần duyệt đúng collection/enrollment scope trước khi mở guest firewall.
- **BLOCKED:** chưa có genuine event ghi vào production `cyberlab`; Collector vẫn disabled. **NOT RUN:** Narrator speech, real VM lifecycle.
- **Git:** branch `feature/final-live-integration`, HEAD `bcc9ca135613831267b81edbfb3e8b52105a03aa`, ahead of `origin/main` by 1 with no divergence. 47 candidate paths (35 tracked changes, 12 untracked), 0 staged, no commit/push. Diff checks pass; `.env`, releases and backups are ignored. Sensitive-path/IP references in candidate reports were redacted.

### Read-only live gate refresh — 2026-12-22 15:44 UTC

- [x] Re-verified the running Wazuh Manager guest through strict pinned SSH and confirmed current-source UAT UI/API/OpenAPI/health availability.
- [x] Re-verified the UAT database target in read-only transactions: loopback `cyberlab_test`, isolated schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`, separate non-superuser runtime/migration identities. Runtime's inability to read Alembic metadata is the expected table-scoped least-privilege boundary; no grants changed.
- [ ] BLOCKED: Windows Agent install needs an elevated Administrator process; host-only enrollment and transport need separately approved guest configuration/sudo.
- [ ] NOT RUN: production genuine-event chain, actual Narrator speech, and exact owner-selected live VM lifecycle operation.
- No data, service, firewall, VM power state, or Git history was modified during the refresh.

### Approved Windows Agent gate preparation — 2026-12-22 16:00 UTC

- [x] Owner approved the exact Windows Agent, host-only enrollment/firewall, and FIM-only collection scope.
- [x] Added and tested the enrollment config helper/operator; the full `scripts/tests` suite passes 38 tests, Python compile and Bash syntax checks pass.
- [x] Copied the two non-secret scripts to a private guest staging directory over pinned SSH and matched SHA-256 digests. No live config or firewall changes have been applied.
- [ ] Owner action required: run the staged operator once through SSH and enter Ubuntu sudo credentials only in the terminal prompt. Next, use an elevated Windows PowerShell for the signed MSI install and verify the agent heartbeat.
- [ ] Production event, actual Narrator speech, exact VM lifecycle and owner acceptance remain separate gates.

### Enrollment parser recovery — 2026-12-22 16:03 UTC

- [x] Diagnosed the first staged operator attempt: Wazuh uses multiple `<ossec_config>` root fragments. The helper stopped before UFW mutation or Manager restart; rollback ran.
- [x] Added repeated-root parsing and regression coverage. Full `scripts/tests`: **40 passed**; Python compilation and Bash syntax checks pass. Updated helper hash matches the guest staging copy.
- [x] Read-only recheck confirms Manager/gateway active, existing 1514 unchanged and 1515 absent.
- [ ] Owner can retry the same approved SSH command and send its output. No new approval or credential in chat is needed; sudo password goes only in the terminal prompt.
- [x] Corrected unsupported `wazuh-control verify` to the official Wazuh 4.14 auth validator `wazuh-authd -t`; added binary preflight and root-only diagnostic capture.
- [x] Re-ran `scripts/tests`: **40 passed**; Python compile, Bash syntax and `git diff --check` pass. Regression coverage confirms validation runs before firewall rules and Manager restart.
- [x] Copied updated non-secret scripts to the existing private guest staging directory through pinned SSH and verified matching SHA-256; operator mode 0700 and helper mode 0600.
- [ ] After the corrected operator succeeds, verify Manager/firewall/listeners; then proceed to elevated Windows Agent installation. No production write/event occurred.

### Read-only state confirmation — 2026-12-22 16:14 UTC

- [x] Confirmed exact guest services `wazuh-manager` and `cyberlab-wazuh-api-gateway` active; host-only 1514/55000 and loopback 55001 listeners remain; 1515 absent.
- [x] Recorded host capacity: 2.96 GiB free RAM, 32% CPU sample, 112.43 GiB free on D:. The Wazuh guest is the only running VMware VM; no additional workload started.
- [ ] Await owner output from the corrected enrollment command. Until it passes, no Agent MSI install/enrollment, production event, live VM power action, or final owner acceptance.
## Cập nhật endpoint Wazuh — 2026-12-22 16:29 UTC

- **PASS — enrollment gate:** owner đã chạy xong operator. Output xác nhận Manager 4.14.11-1 active, enrollment/Agent ports 1515/1514 sẵn sàng và nguồn được giới hạn. Read-only listener check thấy TCP/1514 chỉ bind host-only; authd/1515 bind wildcard, nhưng host probes tới guest NAT trên cả hai cổng đều bị chặn. Kết quả host-only tới 1514/1515 đều kết nối được.
- **PASS — local package preflight:** MSI còn nguyên, Authenticode Valid do Wazuh, Inc ký, SHA-512 khớp gói đã review; chưa có WazuhSvc hay thư mục Agent cài đặt.
- **PASS — installer preparation:** thêm script cài đặt và cấu hình Agent để cấu hình xong trước khi start service. Windows Event Log collectors, Syscollector, SCA, Rootcheck và Active Response bị tắt; FIM chỉ theo dõi thư mục dành riêng của repo. Thư mục hiện chưa tồn tại; script sẽ tạo rỗng và từ chối nếu có sẵn dữ liệu. Script xác minh route VMnet1, hai cổng TCP, chữ ký/hash, backup config, validator Wazuh và trạng thái kết nối. Không tự tạo FIM event.
- **PASS — local checks:** test PowerShell cô lập PASS cho phạm vi XML, backup/replace atomic, rerun idempotent và từ chối cấu hình mơ hồ; ba file PowerShell parse thành công. Đây chưa phải kết quả cài Agent thật.
- **BLOCKED — endpoint:** PowerShell hiện tại không elevated. Chưa chạy MSI, chưa tạo WazuhSvc, chưa enrollment/heartbeat, chưa ghi sự kiện vào production.
- **NOT RUN:** genuine production FIM event/Collector→PostgreSQL→UI, lifecycle VM và Narrator speech vẫn chờ các cổng tương ứng; M07–M14 chưa được nghiệm thu.

## CA-pinned Agent preflight — 2026-12-22 16:45 UTC

- [x] Verify the owner-approved Manager enrollment completion and test host-only versus NAT reachability for 1514/1515.
- [x] Require the Manager CA pin in Windows Agent config; add a pinned SSH/SCP staging wrapper and fail before MSI if certificate validation fails.
- [x] Run targeted XML regression, PowerShell parser checks, valid-CA pin check and wrong-pin rejection check.
- [ ] Owner action: run `scripts/stage-and-install-wazuh-windows-agent.ps1` in elevated PowerShell; enter Ubuntu sudo only at its terminal prompt. Verify Agent `connected`.
- [ ] Separately approve and run one genuine production event; complete Narrator and selected real VM lifecycle acceptance. No production write or VM action is approved by this checklist update.

### Windows Agent route recovery — 2026-12-22 16:54 UTC

- [x] Diagnose route lookup failure: `SelectedSourceAddress` is a CIM object on this host, not a plain string.
- [x] Resolve the CIM `IPAddress` property and verify the actual assigned source on VMware VMnet1 without passing object text to `Get-NetIPAddress -IPAddress`.
- [x] Run route regression tests, parser checks, live read-only host route validation, and `git diff --check`.
- [x] Complete notification-center accessible-name/status and keyboard focus/escape UAT without changing notification read state.
- [ ] Owner reruns the already-approved elevated install wrapper; verify service and connected heartbeat before proceeding.
- [ ] Owner verifies actual Narrator speech; audio capture is unavailable in this model session.
- [ ] Production event, Narrator speech, live VM lifecycle, and owner acceptance remain open gates.

### Current integration checkpoint — 2026-12-22 17:05 UTC

- [x] Reconfirm production DB target/revision with a read-only query: `cyberlab.public` at `20261221_03`; no production write.
- [x] Refresh guest OS/resources/routes/listeners, Manager/gateway health, host-only versus guest-NAT probes, current UAT health, host RAM, Collector-disabled flag and branch ancestry.
- [x] Refresh the current acceptance report and gap register with the post-enrollment/post-CIM-fix state.
- [ ] Owner reruns the corrected elevated Windows Agent installer and returns non-secret result; verify WazuhSvc/heartbeat.
- [ ] Owner listening check for Narrator speech; production event needs its separate gate; VM lifecycle needs exact VM/action authorization. No M07–M14 acceptance recorded.

### Windows Agent retry — 2026-12-22 17:12 UTC

- [x] Fix CIM route-source handling; verify VMnet1 and TCP/1514/1515 read-only on the host.
- [x] Keep MSI un-enrolled during package install; configure/pin CA and validate scope before starting `WazuhSvc`.
- [x] Run targeted PowerShell regression, parse checks and targeted secret-pattern scan.
- [ ] Owner reruns exact elevated install wrapper from `OWNER-UAT.md`; verify service and Manager heartbeat.
- [ ] Continue production event, Narrator speech, named VM lifecycle, final regression/evidence and owner acceptance gates without using test fixtures as live evidence.

### UAT target refresh — 2026-12-22 17:15 UTC

- [x] Recheck current-source UAT database/schema/head using read-only transactions and separate runtime/migration roles.
- [x] Open isolated Dashboard and confirm it renders with no console errors/warnings; no state-changing UI action performed.
- [ ] Keep Narrator speech NOT RUN until owner listening evidence; continue exact live gates only after the scoped endpoint/approval prerequisites.

### Windows Agent retry preflight — 2026-12-22 17:16 UTC

- [x] Verify staged CA pin/CA constraints and staged MSI Authenticode/SHA-512 without installing software.
- [x] Verify WazuhSvc and Agent directory remain absent.
- [ ] Owner runs the approved command in Administrator PowerShell; the already-staged public CA should avoid a repeat Ubuntu sudo prompt.

# Wazuh Windows Agent endpoint gate (2026-12-22 17:22 UTC)

- [x] Diagnose the reported route/CIM failure against the current installer source.
- [x] Verify the actual CIM route object resolves to VMnet1 `<WINDOWS_HOST_ONLY_IP>`; verify TCP/1514 and 1515.
- [x] Re-run targeted PowerShell regression; verify `WazuhSvc` remains absent after the failed pre-fix attempt.
- [ ] Owner reruns the approved install wrapper from Administrator PowerShell and returns sanitized result; then verify Manager heartbeat read-only.

# Wazuh Windows Agent recovery — 2026-12-22 17:30 UTC

- [x] Confirm the signed MSI completed successfully and identify the Windows package executable layout.
- [x] Add safe recovery for the stopped, un-enrolled 4.14.11 partial install; reject service/path/version/key/config drift.
- [x] Run targeted recovery regression and parse checks.
- [ ] Run elevated recovery to verify the protected baseline, apply approved config, start WazuhSvc and confirm Manager heartbeat.


## Collector/endpoint verification — 2026-12-22 17:38 UTC

- [x] Verify Wazuh API using configured CA and read-only account; one active internal Manager agent returned.
- [x] Verify SFTP host-key pin and inspect the alert directory without reading event content; directory currently has no entries.
- [x] Keep Collector worker disabled and production DB untouched.
- [x] Run Windows Agent recovery regression and backend Wazuh parser tests (30 passed).
- [ ] In elevated PowerShell, rerun the documented guarded wrapper; confirm `WazuhSvc` running and Manager sees the Windows endpoint active.
- [ ] After separate owner approval, create one benign FIM event and verify the genuine production path.
- [ ] Finish the approved VM lifecycle, spoken Narrator and owner acceptance gates.


### Read-only runtime reconciliation — 2026-12-22 17:47 UTC

- [x] Verify current-source UAT UI/API health and loopback listeners; confirm OpenAPI count 78.
- [x] Re-guard current test DB identity/revision with runtime and migration roles separately.
- [x] Record that historical test alert rows/checkpoint do not prove a new event; current SFTP directory is empty.
- [x] Leave production services stopped because current default settings enable VM-job and resource-metrics workers.

### Wazuh Agent failure recovery — 2026-12-23 04:54 UTC

- [x] Recheck installed Agent state without changing it: `WazuhSvc=Stopped`, automatic start, exit code 0; `wazuh-agent.state` absent; `client.keys` empty.
- [x] Fix retry eligibility so a previously applied config is accepted only when the approved manager, enrollment, CA path, FIM path and disabled-module scope validate; keep hash-matched MSI-baseline recovery and reject unknown drift.
- [x] Add bounded redacted Wazuh log diagnostics to failed start/connection results; stop polling once the service is confirmed stopped.
- [x] Run the PowerShell Agent configuration regression and parse both installer/config scripts — PASS.
- [x] In elevated PowerShell, collect the sanitized read-only Agent log/config summary and verify the config ACL; SYSTEM Full Control confirmed. No service restart was requested by the diagnostic.
- [ ] Diagnose the actual stop reason, then retry only after the log supports a safe fix. MSI must not be rerun.
- [ ] Verify a real Windows Agent heartbeat before any FIM event or production Collector gate.

### Wazuh Agent ACL diagnosis — 2026-12-23 05:03 UTC

- [x] Record owner diagnostic: stopped service, PowerShell-readable config, expected endpoint/enrollment/FIM values, and Wazuh error 1226.
- [x] Re-run `scripts/tests/test_wazuh_windows_agent_config.ps1` — PASS.
- [x] Read the protected `ossec.conf` ACL from elevated PowerShell; SYSTEM has Full Control, so investigate Wazuh-specific config rejection.
- [ ] Identify the Wazuh 4.14 Windows parser rejection before retrying the service.
- [ ] Only after a supported fix is confirmed, start Agent and verify a real Manager heartbeat; no FIM event until connected.

### Browser UAT and Agent parser follow-up — 2026-12-23 05:22 UTC

- [x] Re-guard isolated current-source UAT (`cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`); Collector and VM-job worker disabled.
- [x] Admin login/dashboard render/sign-out PASS; 390px dashboard has no horizontal overflow. This does not repeat prior role/CRUD/CSV checks and UAT alert counts are not production evidence.
- [x] Run `scripts/tests/test_wazuh_windows_agent_config.ps1` — PASS.
- [x] Record elevated ACL result: SYSTEM has Full Control on `ossec.conf`; this is not an ACL failure.
- [ ] Obtain a sanitized elevated XML-structure/encoding and latest Agent-log summary to isolate error 1226. Do not restart or reinstall Agent before a supported fix.
- [ ] Then verify heartbeat, perform the separately approved genuine production event path, and complete outstanding live VM/Narrator/owner-acceptance gates.

### Expected Agent config comparison — 2026-12-23 05:23 UTC

- [x] Generate the exact transformed Windows Agent config in memory from the MSI baseline and validate its project XML/settings contract — PASS.
- [x] Record expected output: 4,518 bytes, one root, ten top-level sections, UTF-8 without BOM, SHA-256 `1E0B3C675DEE604F99CA2A2ABCAB4B81455B52467E7D6C15A04DCEC025E912DB`.
- [ ] Compare this expected hash/structure against the owner-readable live file and inspect the sanitized recent Agent log before any service start.

### Read-only elevated diagnostic helper — 2026-12-23 05:30 UTC

- [x] Add `scripts/diagnose-wazuh-windows-agent.ps1`: Admin-token guard, config hash/structure summary, filtered redacted log summary, no mutation commands.
- [x] Add and run `scripts/tests/test_wazuh_windows_agent_diagnostic.ps1` — PASS; also invoke the diagnostic under the current non-elevated token — expected BLOCKED/exit 2.
- [ ] Owner runs the documented one-line diagnostic from Administrator PowerShell and returns only its sanitized output; then compare current hash to `1E0B3C675DEE604F99CA2A2ABCAB4B81455B52467E7D6C15A04DCEC025E912DB` before any service start.

### Wazuh Manager VM start preflight — 2026-12-23 05:37 UTC

- [x] Recheck host RAM and exact `dedicated Wazuh VM` VMX identity/topology; stable readings remain above 6 GiB.
- [x] Confirm `VMAuthdService` is Automatic but Stopped and VMware authd/vmrun binaries have valid signatures.
- [x] Add and run `logs/uat/start-wazuh-manager-vm.ps1 -PreflightOnly` — PASS/no action; exact VM is registered and not running.
- [ ] From Administrator PowerShell, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <WINDOWS_PROJECT_ROOT>\logs\uat\start-wazuh-manager-vm.ps1`; this starts the authorized VMware auth service if needed and only the exact Wazuh guest after rechecking >=6 GiB RAM.
- [ ] After guest start, reverify pinned SSH/Manager health, then run the separate elevated Windows Agent diagnostic. Do not restart the Windows Agent until error 1226 is isolated.

### Current continuation — 2026-12-23 05:43 UTC

- [x] Recheck UAT health/listeners and run focused backend/frontend regressions — PASS (health 200, 30 backend parser tests, 13 frontend API/route tests).
- [x] Record the owner `icacls` result — PASS: SYSTEM and BUILTIN\Administrators have Full Control; do not change ACLs.
- [x] Guarded preflight exact Wazuh guest — PASS/no action, 6.43/6.43/6.45 GiB; VMAuthdService remains stopped.
- [ ] In Administrator PowerShell, run `scripts/diagnose-wazuh-windows-agent.ps1` to capture config hash/XML parse and filtered log evidence. Do not start/reinstall the Agent until the `(1226)` cause is isolated.
- [ ] In Administrator PowerShell, run the approved `logs/uat/start-wazuh-manager-vm.ps1`, then verify guest SSH and Manager health. Do not power-cycle any other VM.
- [ ] Finish production genuine-event gate (requires its scoped approval), selected VM lifecycle, remaining Browser UAT/Narrator, and owner acceptance. No production data or VM state changes are implied by these pending items.

### Isolated PostgreSQL regression — 2026-12-23 05:49 UTC

- [x] Run M07 PostgreSQL security integration suite under its loopback/test-database guards — **29 passed**, one Starlette/httpx deprecation warning; disposable schema teardown completed.
- [ ] Complete elevated Windows Agent diagnostic and exact Wazuh guest start, then verify Manager/Agent connectivity before any production event gate.

### Wazuh 4.14.11 configuration contract — 2026-12-23 05:52 UTC

- [x] Cross-check the native Windows default config root/client shape and the documented `server_ca_path` field against versioned Wazuh 4.14 sources.
- [ ] Still require elevated read-only verification of the installed file's hash/XML sections and redacted Agent log; do not infer native parser success from project XML validation or docs.

### Current continuation — 2026-12-23 06:34 UTC

- [x] Record owner `icacls` evidence for `ossec.conf`: SYSTEM Full Control and Administrators inherited Full Control; make no ACL changes.
- [ ] From elevated PowerShell, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <WINDOWS_PROJECT_ROOT>\scripts\diagnose-wazuh-windows-agent.ps1 -ManagerAddress <WAZUH_MANAGER_HOST_ONLY_IP>`. Review XML status, expected/current hash comparison and sanitized log summary before any Agent recovery.
- [ ] From elevated PowerShell, run the already approved `<WINDOWS_PROJECT_ROOT>\logs\uat\start-wazuh-manager-vm.ps1`; it rechecks the exact VM and RAM threshold before starting the VMware auth service and Wazuh VM. If it fails, capture the non-secret diagnostic and do not repair/reinstall VMware unattended.
- [ ] Resume Browser UAT only after the owner desktop/browser is available; actual Narrator speech still needs listening evidence.
- [ ] Keep production event, real VM lifecycle, Git publication and M07–M14 owner acceptance behind their respective gates.

### Current continuation — 2026-12-23 06:43 UTC

- [x] Reconfirm UAT listeners, process ancestry and direct read-only SQL target: `5176/8013` respond 200; `cyberlab_test`, isolated schema and runtime role were verified; workers are disabled.
- [x] Reobserve Chrome after Guest-mode input error; the profile chooser remained and one retry failed with `failed to activate captured window`; no login/form action or UAT write occurred.
- [ ] Continue interactive acceptance only when a usable browser session is available; preserve previously PASS assertions instead of repeating them.
- [ ] Await the elevated Windows Agent diagnostic before any Agent recovery; keep VMware service/guest handling behind the approved guarded helper.

### Exact Wazuh guest preflight — 2026-12-23 06:45 UTC

- [x] Run the existing `-PreflightOnly` helper: exact VMX matched, RAM 6.85/6.85/6.87 GiB, zero running guests, no service/VM changes.
- [ ] Have owner run the approved helper from Administrator PowerShell to start only `VMAuthdService` and `dedicated Wazuh VM`; capture result and any non-secret service error. Do not manually repair/reinstall VMware.

### Focused regression refresh — 2026-12-23 06:54 UTC

- [x] Run Windows Agent config/diagnostic PowerShell regressions — **2 PASS**.
- [x] Run Wazuh integration script tests — **40 PASS**.
- [x] Run backend Wazuh parser regression — **30 PASS** (rerun from `backend/` after correcting an initial repository-root import-path error).
- [x] Run guarded M07 PostgreSQL regression on isolated `cyberlab_test` schemas — **29 PASS**, one existing deprecation warning.
- [x] Run frontend tests/lint/typecheck — **62 PASS**, lint PASS, typecheck PASS.
- [x] Scan 57 changed/added paths for private-key blocks and credential patterns; no match. `git diff --check` PASS.
- [ ] Owner runs `<WINDOWS_PROJECT_ROOT>\scripts\diagnose-wazuh-windows-agent.ps1` in Administrator PowerShell and shares its output; no Agent start/reinstall before the native `(1226)` cause is understood.
- [ ] Resume only the approved exact-VM start helper, production-event gate, remaining Browser UAT/Narrator, and selected real VM lifecycle after their existing prerequisites/approvals.

### Current runtime/resource recheck — 2026-12-23 06:57 UTC

- [x] Recheck host resources and live endpoints: 6.88 GiB RAM available, CPU 6%, D: 112.54 GiB free; UAT UI/API return 200.
- [x] Recheck Wazuh guest access: auth service Stopped/1067, no running VM, host-only SSH probe false; no service/VM action taken.
- [ ] Obtain elevated read-only Agent diagnostic output before any Agent restart or repair.

### Elevated Agent diagnostic and exact VM preflight — 2026-12-23 07:42 UTC

- [x] Record owner Admin diagnostic: current file reads and parses as XML under .NET, SHA-256 matches the reviewed 4,518-byte config, one root; native `(1226)` remains in the Wazuh log at `07:41:45` and is not declared stale.
- [x] Re-run exact VM `-PreflightOnly`: PASS/no action, exact VMX, 6.89 GiB in all three RAM samples, zero guests, auth service Stopped.
- [ ] Owner runs the approved guarded VM-start helper from Administrator PowerShell. Do not try another Agent start while Manager is offline.
- [ ] After guest/Manager health is verified, continue the approved Agent recovery, then proceed to the outstanding production-event, browser/Narrator and real VM lifecycle gates.

### Windows service and endpoint recheck — 2026-12-23 07:47 UTC

- [x] Verify Wazuh service image path/start account and directory ACL read-only; no permission defect found.
- [x] Verify current host RAM sample (6.82 GiB) and loopback UAT health (5176/8013, HTTP 200).
- [ ] Run the already-approved VM-start helper as Administrator; Manager is currently unreachable because VMware auth service remains stopped/1067.
- [ ] Keep Agent stopped until Manager is healthy; then run the approved Agent recovery/heartbeat check.

### Post-resume state check — 2026-12-23 07:48 UTC

- [x] Reconfirm UAT health, current service states, running-VM list, RAM, and bounded guest port probes — UAT PASS; Manager/Agent and guest connectivity remain unavailable.
- [x] Query recent SCM/Application events read-only; no new SCM VMAuthd attempt is evidenced, and the crash cause remains unresolved.
- [ ] Owner runs the approved guarded exact-VM helper in Administrator PowerShell; send its non-secret output for the next troubleshooting step.

### Wazuh Manager live recovery — 2026-12-23 08:20 UTC

- [x] Owner ran the approved guarded helper for only the exact `dedicated Wazuh VM` VM; strict pinned SSH verifies Manager 4.14.11-1 and its gateway are active, with host-only 1514/1515/55000 reachable.
- [x] Confirm current Windows Agent service state read-only: `WazuhSvc=Stopped/Automatic`; confirm isolated UAT health `5176/8013=HTTP 200`.
- [ ] In elevated PowerShell, run the approved in-place Agent recovery/start wrapper now that Manager is online; verify native startup and Manager heartbeat. Do not reinstall MSI or create a FIM event unless this check first passes.
- [ ] Re-read exact guest UFW rules with owner sudo authentication; current host-only probes pass, but this check did not inspect UFW policy.
- [ ] Continue production event, browser/Narrator, selected VM lifecycle and owner acceptance only at their existing gates; no production write or Git publication has occurred.

### Windows Agent XML parser fix — 2026-12-23 08:28 UTC

- [x] Reproduce the native `(1226)` after Manager startup and inspect current error timestamp; service still stops and no heartbeat/FIM event exists.
- [x] Trace the live `<?xml` byte prefix to `XmlDocument.Save()` adding a declaration; confirm Wazuh 4.14.11 Windows default omits it and its native XML reader does not support processing instructions.
- [x] Set `OmitXmlDeclaration=$true`; test recovery from a declared config and verify atomic output omits the declaration. Config/diagnostic regressions and all four PowerShell syntax checks PASS.
- [ ] Run the already-approved elevated Agent recovery wrapper once to apply corrected config, verify native service startup and Manager heartbeat. MSI remains installed; do not reinstall or create a FIM event on failure.
# Live integration follow-up — 2026-12-23 08:51 UTC

- **BLOCKED:** Windows Wazuh Agent heartbeat. The owner-run recovery wrapper refused because `WazuhSvc` is Running; this attempt did not modify files or service state. Manager API still lists only internal agent `000`.
- **Next action:** owner runs the read-only elevated diagnostic in `docs/reports/m11-m14/OWNER-UAT.md`; the Codex token failed closed with `Administrator_required` before reading protected files. Review config hash, approved scope and redacted logs before any repair. Do not rerun the wrapper while the service is Running.

### Theo dõi sửa danh tính TLS của Wazuh Agent — 2026-12-23 09:11 UTC

- [x] Xác nhận cert Manager trình bày khớp pin đã stage và cô lập sai lệch IP identity (CN=Wazuh, không SAN).
- [x] Chuẩn bị xoay cert/key Manager có guard, backup chỉ root đọc, kiểm cert/key/config, rollback và một lần restart giới hạn.
- [x] Chỉ cho phép recovery Agent Running nhưng chưa enrollment sau khi xác minh; vẫn từ chối Agent đã enrollment, trạng thái service chuyển tiếp, sai path/version hoặc config drift.
- [x] Lấy/pin public certificate mới trước khi thay Windows nguyên tử; giữ nguyên MSI và FIM-only scope.
- [x] Chạy regression/parser PowerShell, OpenSSL certificate self-test tạm, secret scan và diff/whitespace checks.
- [ ] Owner chạy xoay Manager đã duyệt từ PowerShell để nhập sudo Ubuntu; xác minh tls_verify_ip=PASS.
- [ ] Owner chạy wrapper Windows nâng quyền với SHA-256 trả về; xác minh heartbeat Agent active qua Wazuh API.
- [ ] Chỉ thực hiện genuine event sau heartbeat; không tuyên bố nghiệm thu khi chưa có evidence độc lập.

### TLS recheck và Agent recovery — 2026-12-23 09:25 UTC

- [x] Xác minh cert Manager live có CN/SAN IP, CA constraint và TLS hostname/IP verification PASS.
- [x] Xác nhận rotation helper từ chối old-pin mismatch trước mọi mutation; không chạy lại rotation.
- [ ] Chạy Agent wrapper trong Administrator PowerShell với pin <current-Manager-certificate-fingerprint>.
- [ ] Xác minh Manager API heartbeat của <registered-windows-agent>.
- [ ] Chỉ chạy genuine FIM event sau khi heartbeat PASS và có gate phù hợp.

### Regression certificate pin — 2026-12-23 09:27 UTC

- [x] Kiểm thử pin DER đúng, từ chối pin sai và từ chối cert non-CA bằng chứng thư tạm; không ghi vào certificate store.

### Wazuh Agent heartbeat — 2026-12-23 09:32 UTC

- [x] Chạy wrapper elevated với cert Manager có CN/SAN IP đã pin; partial-install recovery PASS, không chạy lại MSI.
- [x] Xác minh WazuhSvc Running, Agent 4.14.11-1 `connected`; read-only Manager API xác minh `<registered-windows-agent>=active`, Manager 4.14.11.
- [x] Xác minh SSH host-key-pinned SFTP authentication; chưa có alerts.json trước FIM.
- [ ] Xin phê duyệt riêng trước khi bật production Collector/ghi event: tạo đúng một benign FIM file trong `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test`, thu và kiểm chứng chuỗi production; không chạy trước phê duyệt.
- [ ] Sau gate: xác minh Dashboard, notification, incident, audit, CSV; hoàn thiện Narrator owner check và VM lifecycle test được chọn.

### Collector initial source regression — 2026-12-23 09:37 UTC

- [x] Sửa trạng thái SFTP `alerts.json` chưa tồn tại ở initial poll; lần tạo file mới được đọc từ offset 0, không bị bỏ qua như historical data.
- [x] Giữ fail-closed nếu file mất sau checkpoint; parser/source regression 32/32 PASS và read-only Manager/SFTP preflight PASS.
- [ ] Chỉ bật Collector production và ghi event thật sau phê duyệt owner; sau đó xác minh toàn bộ Dashboard → Notification → Incident → Audit → CSV.

### Production policy preflight — 2026-12-23 09:37 UTC

- [x] Read-only xác nhận `cyberlab` loopback, runtime role `cyberlab_app`, migration revision `20261221_03`, không có checkpoint cho `local-manager`.
- [x] Read-only xác nhận chưa có production `security_policies`; FIM add rule 554 level 5. Threshold policy sẽ áp dụng toàn cục cho tất cả alert ở/qua ngưỡng.
- [ ] Chờ owner phê duyệt collector production + policy (hoặc để nguyên BLOCKED); không ghi production khi chưa được duyệt.
- [x] Xác minh read-only quyền runtime theo cột và audit immutable; targeted PostgreSQL security/agent workflow 1/1 PASS trong test schema.

### Live integration continuation — 2026-12-23 10:07 UTC

- [x] Xác minh độc lập Manager API: Manager 4.14.11, 2 agents, `<registered-windows-agent>=active`; không in credential.
- [x] Hoàn thành Admin login → Dashboard → logout smoke bằng source hiện tại trong `cyberlab_test`; Collector/job workers tắt, temporary pair đã dừng.
- [x] Xác minh loopback UAT 5176/8013 HTTP 200 và guest OS/storage/interface/route qua SSH host-key pinning.
- [ ] Chờ phê duyệt production policy/Collector + đúng một genuine benign FIM event; sau đó mới kiểm tra Dashboard, Notification, Incident, Audit và CSV.
- [ ] Hoàn thành Narrator speech bằng owner listening test và live VM lifecycle bằng exact owner-selected VM/action.
- [ ] Hoàn thiện release evidence và Git review; chưa stage/commit/push hoặc đánh dấu owner acceptance.

### Live integration update — 2026-12-23 10:24 UTC

- [x] Owner-run Windows Agent wrapper PASS: Wazuh 4.14.11-1, service Running/connected, narrow FIM path only; no MSI rerun or test event.
- [x] Independent CA-verified Manager API PASS: 2 agents; `<registered-windows-agent>=active`; Manager `Wazuh v4.14.11`.
- [x] Read-only production DB guard PASS: `cyberlab`/`public`, zero security policies and zero `local-manager` checkpoints; Collector remains disabled.
- [x] Isolated UAT loopback endpoints `5176/8013` return HTTP 200; no test records were copied to production.
- [ ] Obtain exact owner decision for a temporary level-5 production policy (global effect on every alert at level 5+) and one genuine FIM file event; then validate the complete production event chain.
- [ ] Complete actual Narrator listening evidence and selected live VM lifecycle; current host free RAM is 3.12 GiB, below the 4 GiB threshold for starting another VM.
- [ ] Review exact current Git changes and obtain separate authorization before stage/commit/push. No Git action occurred.

### Safe production service restoration — 2026-12-23 10:33 UTC

- [x] Start current-source production API/UI on loopback `8000/5173` with VM-job, inventory sync, metrics and Collector workers disabled for this session.
- [x] Verify API health, Swagger, 78 OpenAPI paths, frontend API proxy, loopback-only listeners, production DB revision `20261221_03`, and no migration/application write.
- [ ] Do not enable the production Collector until the owner approves the global level-5 policy and one genuine benign FIM event.
- [ ] Complete Narrator listening, selected live VM lifecycle and owner acceptance; current host available RAM is 2.77 GiB.

### Host-only firewall and isolated UAT refresh — 2026-12-23 16:31 UTC

- [x] Owner-provided UFW evidence confirms host-only inbound source restriction for ports 22, 55000, 1514 and 1515; routed traffic is disabled. NAT outbound remains enabled.
- [x] Verify production 5173/8000 and isolated UAT 5177/8014 loopback HTTP 200. The test guard identifies cyberlab_test / m12_test_164f760d21a644baa506437ee4b6ab8a / 20261221_03; no sign-in or write occurred.
- [ ] Do not use the separately observed 5175/8012 pair until its database/schema target is verified.
- [ ] Finish owner Narrator listening evidence at the prepared UAT login; production genuine-event chain still requires its own explicit policy/event approval.
- [ ] Do not run a live VM lifecycle operation: only dedicated Wazuh VM is reported running and no safe, separately selected VM/action is available. No VM state changed.
- [ ] Review and authorize any Git checkpoint separately; this update performed no Git operation.

### Wazuh package, host and credential recheck — 2026-12-23 16:47 UTC

- [x] Verify 4.14.11-1 package SHA-256 against the pinned provisioning value and verify the embedded Wazuh GPG signature plus all signed DEB member hashes using the official key fingerprint; no reinstall or upgrade.
- [x] Verify pinned SSH identity, Ubuntu 24.04.5, 2 vCPU, Manager active, guest RAM/storage, host-only/NAT interfaces and route; owner UFW output confirms host-only inbound port restrictions and routed traffic disabled.
- [x] Rotate the approved exposed cyberlab_migrator credential, update only ignored backend/.env, and verify production/test migration logins and runtime cyberlab_app logins. Production remains at 20261221_03; no data/schema change.
- [ ] Await explicit approval for production Collector activation, a temporary level-5 auto-incident policy (all new alerts at level 5+ may match), and one benign FIM file create in the approved Windows test folder.
- [ ] Complete owner Narrator observation. Keep live VM lifecycle NOT RUN: host has 0.93 GiB available and only the Wazuh Manager VM is running.
- [ ] Keep M07–M14 NOT READY until the genuine production event chain and remaining acceptance evidence are verified; no Git checkpoint has been created.

### Final Wazuh integration gates — refresh 2026-12-23 16:51 UTC

- **PASS:** Wazuh read-only API reports two active agents; host-key-pinned SFTP metadata check confirms the alert file is absent without reading alert content. Collector remains disabled and production data is unchanged.
- **PASS:** production and isolated UAT UI/API endpoints returned HTTP 200; `git diff --check` passed; no staged paths; ignored local env file is untracked.
- **BLOCKED:** production Collector plus a level-5 auto-incident policy and genuine FIM event require explicit owner approval because the policy affects all level-5+ alerts and the flow writes production alert/incident/notification/audit records.
- **NOT RUN:** owner Narrator spoken-output check and an exact, owner-selected safe live VM lifecycle operation. Do not mark M07–M14 ready or accepted until these gates and final review are complete.

### Production Wazuh execution blocker — 2026-12-23 16:53 UTC

- **BLOCKED:** command execution policy rejected the controlled backend stop/start before it ran. Collector remains disabled; no production policy or FIM file was created. Do not retry through another process-control API.
- **BLOCKED:** production policy UI requires owner Admin sign-in. Login page is open for manual takeover; no password was entered. The previously approved exact workflow can resume after authentication and an approved restart path is available.

### Production Admin session — 2026-12-23 17:09 UTC

- **PASS:** Admin login to production policy UI confirmed; current policy count is zero. No policy or data was written.
- **BLOCKED:** Collector still requires the controlled backend restart previously rejected by execution policy. Keep the approved policy/event sequence together; do not create the global threshold policy until Collector runtime can be activated.

### Collector activation handoff — 2026-12-23 17:17 UTC

- New safe helper: `scripts/enable-production-wazuh-collector.ps1`. PowerShell 5.1 parser and no-change dry-run passed. Database guard verified production `cyberlab/public` as `cyberlab_app` on loopback; exact backend listener matched and frontend is excluded.
- Agent-side restart is blocked by execution policy. Owner-run exact command: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File <WINDOWS_PROJECT_ROOT>\scripts\enable-production-wazuh-collector.ps1 -Enable`.
- Until that returns PASS, do not create the enabled global policy or FIM marker. No production changes occurred in this step.

### Production Wazuh event attempt — 2026-12-23 17:33 UTC

- [x] Owner approved the production Collector, one enabled global minimum-level-5/auto-incident policy, and exactly one benign marker in the approved FIM folder.
- [x] Collector activation target verified: `cyberlab/public`, runtime `cyberlab_app`, loopback; current API health is 200 and the database checkpoint is healthy. Two Manager agents are active.
- [x] Created the temporary policy and then disabled it. Audit contains one successful policy-create and one successful policy-update record. The disabled row is retained for audit history.
- [x] Created exactly one marker at `<WINDOWS_PROJECT_ROOT>\logs\wazuh-fim-test\cyberlab-live-fim-acceptance-20261223.txt`; left it in place to avoid a delete alert.
- [x] Owner diagnostics confirm the Windows Agent is Running, enrolled, valid XML, no recent warnings, and FIM realtime is enabled only for the approved path. Required single-Manager processing daemons were reported Running.
- [x] Read-only persistence recheck at 17:40 UTC: pinned SFTP still reports no `alerts.json`; the Collector checkpoint continues updating as healthy and DB alert/incident/notification counts remain zero.
- [ ] **FAIL — genuine FIM alert not observed:** production database still has 0 Wazuh alerts, incidents, and notifications. The approved marker has not been located in the Manager files; do not claim the end-to-end alert chain passed.
- [ ] **NOT RUN:** Dashboard, notification, incident, alert-audit and CSV checks for this event, because no alert arrived. Run them only after the source issue is diagnosed and a new event is separately authorized.
- [x] **PASS — Manager read-only output received:** owner supplied `jsonout_output=yes`, `log_alert_level=3`, and root metadata for `alerts.json` (2,641,640 bytes) and `alerts.log` (1,338,766 bytes). This does not prove the approved marker is in either file.
- [ ] **NEXT — SFTP source visibility:** compare the Manager alert directory with the restricted chroot bind mount and SFTP account read permission using the read-only command recorded in `docs/reports/m11-m14/OWNER-UAT.md`. Do not modify mounts, ACLs, services, policy, or create another marker before reviewing that output.
- [ ] Narrator spoken-output UAT and safe owner-selected app-mediated VM lifecycle remain NOT RUN. Final M07–M14 status remains NOT READY.
- [x] Record owner-supplied Windows Agent and Manager daemon evidence without promoting it to an end-to-end alert PASS; preserve the failed genuine-event result and unresolved SFTP visibility check.
- [x] Final focused regression recheck at 18:00 UTC: 40 Wazuh helper tests, 32 parser/SFTP tests, 29 guarded PostgreSQL security/RBAC tests, Windows PowerShell regressions/parser, Bash isolated cert self-test, and frontend 62 tests/lint/typecheck/build all PASS; event-chain acceptance remains open.

### Live integration revalidation — 2026-12-23 18:32 UTC

- [x] Recheck exact VM list, pinned SSH guest identity, host/guest resources, interfaces/routes/listeners, host-only and NAT port probes, DB target/revision/head, Manager API, active Agents and local service health. No VM, network or database mutation occurred.
- [x] Confirm current Wazuh state: Manager 4.14.11, two active agents, production Collector enabled, one disabled policy, and production Alembic `20261221_03`.
- [ ] **FAIL/not verified:** Manager file exists in guest-root view but pinned SFTP cannot see it; production Wazuh alert count is 0.
- [ ] **BLOCKED:** owner read-only mount/chroot/permission/approved-marker check. Production cursor is at missing-source sentinel and byte zero; review potential historical catch-up before any mount visibility change.
- [ ] **NOT RUN:** alert-backed Dashboard/Notification/Incident/Audit/CSV acceptance, Narrator spoken output and app-mediated lifecycle of an exact owner-selected VM. Keep M03–M06 accepted; do not open M15.

### Access refresh — 2026-12-23 18:41 UTC

- [x] Recheck branch, pushed commit, clean working tree, production/UAT UI availability and the documented `/api/v1/health` route; all returned the expected state.
- [ ] **BLOCKED:** pinned SSH `sudo -n` cannot run the read-only source/chroot/marker check because the guest requires interactive sudo authentication. No privileged command ran.
- [ ] **BLOCKED:** current Windows desktop is locked, so stop Browser UAT computer interaction until the owner unlocks it. No login or UAT mutation occurred.
- [ ] Preserve current live-event result as FAIL/not verified and downstream event chain, Narrator speech and owner-selected VM lifecycle as NOT RUN.

### Collector backfill safety review — 2026-12-23 18:46 UTC

- [x] Trace missing-source sentinel through `WazuhSFTPAlertSource.read()`, `SecurityCollectorWorker.run_once()` and the matching regression test. Confirmed first visible source starts at byte zero and is parsed.
- [ ] **BLOCKED — production source visibility:** decide and approve a bounded cursor/backfill procedure before repairing SFTP visibility; current Manager file contains about 2.64 MB of existing history.
- [ ] Keep genuine marker ingestion and downstream application assertions open; do not label the event PASS from Manager file existence alone.

### SFTP mount ordering correction — 2026-12-23 19:00 UTC

- [x] Confirm the owner-provided Manager output: JSON alert output enabled at level 3; `alerts.json` and `alerts.log` exist in the guest-root view.
- [x] Use strict pinned SSH read-only checks to confirm the mount unit is inactive/enabled, the SFTP target is unmounted with no alert file, and the current-boot journal records an ordering cycle with `local-fs.target`.
- [x] Implement a corrected mount unit template and fail-closed repair helper; validate focused tests, Bash syntax, PowerShell parser and diff whitespace.
- [x] Owner applied the corrected mount ordering and confirmed the alert bind mount active with `ro` options; automatic mount activation remains disabled.
- [x] Owner approved skipping all existing history. Guarded production preflight/apply/verify set cursor to the verified EOF; no history was imported, and one approved genuine marker produced alerts 145/146.

### Current live acceptance gates — 2026-12-24 15:26 UTC

- [x] Verify production target/cursor and real FIM ingestion in read-only PostgreSQL checks: `cyberlab/public`, runtime `cyberlab_app`, 305 alerts, no gap, `initial_history_skipped=true`.
- [x] Check guarded Collector helper syntax and the `-Disable -WhatIf` path without changing runtime state.
- [ ] **BLOCKED — browser alert/CSV acceptance:** Admin must inspect the existing marker alerts and export CSV in the production browser; do not create another marker.
- [ ] **BLOCKED — incident/notification acceptance:** the available rule-level policy is global and cannot be restricted to this agent/rule. Do not enable it or create synthetic/manual rows. Resolve with a specifically scoped product decision.
- [ ] **BLOCKED — Wazuh guest availability:** Manager VM is stopped; one host sample was 3.35 GiB available, below the 4 GiB start gate. Narrator and app-mediated lifecycle also remain NOT RUN.

### M07–M14 live continuation — 2026-12-24 18:19 UTC

- [x] Read-only verify production/UAT health and exact running VM inventory; no VM power action.
- [x] Read-only verify pinned guest Manager active, alert path `ro`, disk headroom and observed NAT default route; do not claim complete egress isolation.
- [x] Read-only verify production cursor at EOF 19,222,528, source generation match, no gap/pending bytes, and 347 alerts / 0 incidents / 0 notifications / 0 enabled policies.
- [x] Run targeted HMAC-verifier and elevated-diagnostic PowerShell regressions; both PASS.
- [ ] **BLOCKED:** Wazuh Agent 001 is disconnected. Fresh live key-match needs an elevated Windows process and interactive guest sudo; no key/registration/service changes were attempted.
- [ ] **BLOCKED:** current Chrome window activation failed twice; no new browser action or acceptance evidence was recorded.
- [ ] **NOT RUN:** a second genuine production marker, event-specific incident/notification chain, local CSV file-save confirmation, Narrator speech and app-mediated VM lifecycle. Do not reuse the prior one-event approval or enable the broad policy. M07–M14 remains NOT READY; M15 is not started.

### M10 — thời điểm policy ảnh hưởng sự kiện — 2026-12-24 18:31 UTC

- [x] Đối chiếu chỉ đọc alert endpoint thật với lịch sử audit policy; xác nhận policy ngưỡng 5 đã bị tắt trước khi alert 145 được tiếp nhận.
- [x] Đính chính diễn giải trạng thái downstream: với policy đang tắt như đã ghi nhận, alert này không được kỳ vọng tạo incident/notification; chưa có bằng chứng lỗi.
- [ ] **BLOCKED:** Agent endpoint 001 vẫn mất kết nối; đối chiếu HMAC trực tiếp cần PowerShell nâng quyền và sudo tương tác trên guest.
- [ ] **NOT RUN:** sự kiện khác khi policy bật, xác minh incident/notification tự động theo sự kiện và UAT downstream. Phê duyệt một sự kiện trước đó đã dùng; cần phê duyệt phạm vi mới trước khi tạo marker production hoặc mở policy lần nữa.

### Wazuh Agent transport — kiểm tra tiếp theo

- [x] Kiểm tra host-only TCP: Manager enrollment TCP/1515 kết nối được; Agent TCP/1514 không kết nối được.
- [x] Xác minh Agent service đang chạy, XML parse và FIM scope đúng; log mới có duplicate-IP enrollment và server-unavailable.
- [ ] **BLOCKED:** guest service diagnostics cần sudo; `sudo -n` bị từ chối. Manager service active và listener 1514 tồn tại, nhưng loopback probe thất bại. Chưa restart hoặc sửa registration.
- [ ] **NOT RUN:** khôi phục TCP/1514, xác minh Agent connected/heartbeat, rồi mới cân nhắc event production có phê duyệt riêng.

### Browser UAT — runner hiện có

- [x] Xác minh `frontend/package.json`: `npm test` chạy Node built-in tests, không phải browser E2E; không có Playwright/Cypress/Selenium dependency hoặc package cài sẵn.
- [ ] **NOT RUN:** Browser UAT trên source hiện tại. CUA activation đã lỗi ở lần trước; chưa tạo browser run mới và không cài thêm dependency. Chạy lại khi browser automation/session tương tác dùng được; giữ nguyên các assertion đã PASS trước đây.

### Hồi quy trình xác minh key Agent — 2026-12-24 23:34 UTC

- [x] Nguyên nhân gốc: mã verifier Base64 chiếm `sys.argv[1]`; remote code dùng nhầm làm HMAC nonce và phân loại lỗi đối số thành `manager_key_read` trước khi đọc `client.keys`.
- [x] Sửa truyền argv bằng `sys.argv.pop(1)` và trả trạng thái riêng `invalid_challenge`.
- [x] Regression fixture xác minh nonce, proof, Agent ID và name đến đúng vị trí; targeted PowerShell test **PASS**.
- [x] Owner rerun helper sau fix: `KEY_MATCH=PASS`, xác nhận Agent ID/name/key khớp Manager record; không thay key/registration.
- [ ] **BLOCKED:** Agent vẫn disconnected, TCP/1514 fail. Cần chẩn đoán trạng thái daemon/listener/UFW/log với sudo; chưa restart service.
- [x] GET `/manager/status` qua credential Collector bị từ chối HTTP 403; giữ nguyên least-privilege roles, không mở rộng quyền API.
- [x] Owner chạy lại HMAC verifier đã sửa: `KEY_MATCH=PASS`; Agent ID/name/key khớp Manager record. Không đổi key hoặc enrollment.
- [x] Owner đã đăng nhập Admin trong UAT; Dashboard, Notification Center và CSV/audit assertion trên `cyberlab_test` đã xác minh. Production event chain, Narrator và app-mediated VM lifecycle vẫn chưa đạt.
- [x] Read-only transport recheck: `WazuhSvc=Running`, guest Manager `active`, host TCP/1514 FAIL and TCP/1515 PASS. Listener snapshot reports 1514 queue 129/128; root logs are still needed before diagnosing or changing service.
- [x] Production read-only preflight: guarded target `cyberlab/public`/`cyberlab_app`/loopback, 347/0/0/0 counts, healthy history-skipped cursor at EOF 19,222,528, and zero new SFTP bytes. No production write.
- [x] Browser UAT on guarded `cyberlab_test`: Admin Dashboard, Notification Center live/close with unread count preserved, local CSV download, and successful `report.export` audit with 2,408 UAT rows. Do not treat UAT rows as production Wazuh events.

### Owner-run transport diagnostic — 2026-12-25 04:31 UTC

- [x] Chạy root read-only Manager status/log/listener inspection bằng sudo tương tác. Required daemons active; warning/error journal empty; Manager auth log confirms duplicate-IP enrollment rejection and preserves Agent 001 because force replacement is disabled.
- [x] Owner-run elevated Windows diagnostic confirms WazuhSvc Running, state disconnected, config XML and FIM scope PASS; prior HMAC ID/name/key comparison PASS. Agent log includes duplicate-IP enrollment rejection and TCP/1514 timeout.
- [ ] **FAIL/BLOCKED:** TCP/1514 accept queue remains `129/128`; the root cause of `wazuh-remoted` not draining it is unresolved. Do not enable force, delete/re-enroll Agent 001, change keys, restart services or alter firewall from this evidence alone.
- [ ] **NOT RUN:** production post-cursor event and Dashboard → Notification → Incident → Audit → CSV chain; Narrator speech; app-mediated VM lifecycle. Preserve current production data/cursor and M03–M06 acceptance. M07–M14 remains NOT READY; M15 stays unopened.

### Wazuh reconnect and UAT recheck — 2026-12-25 05:41 UTC

- [x] Read-only pinned Manager API confirms Windows Agent 001 active with a fresh heartbeat; guest `wazuh-remoted` shows an established TCP/1514 connection and listener queue `0/128`. No service or identity change was made.
- [x] Run guarded production read-only cursor/source inspection: exact `cyberlab/public` target and unchanged counts; current source generation differs from the cursor and has 29 valid JSON records at the latest sample, with no syscheck record.
- [x] Restore isolated Browser UAT from its read-only `cyberlab_test` guard, with Collector/job/metrics disabled; browser Audit and Dashboard read successfully.
- [ ] **BLOCKED:** preserve the current new Wazuh source generation; do not import, skip or resume the Collector until an approved recovery path safely reconciles the generation mismatch.
- [ ] **NOT RUN:** new event-specific production chain, local production CSV save, Narrator speech and app-mediated VM lifecycle. M07–M14 remains NOT READY; M03–M06 stay accepted; M15 stays unopened.

### Production runtime restoration — 2026-12-25 05:45 UTC

- [x] Start the guarded production UI/API on loopback after verifying the production DB role/target; process-only overrides keep Collector, VM job worker, inventory sync and metrics disabled. `.env` remains unchanged.
- [x] Verify production health/OpenAPI/UI and isolated UAT health/UI return HTTP 200. No migration, Collector run, VM action or database mutation occurred.
- [ ] Keep the production Collector off until the source-generation mismatch has a reviewed recovery path; continue only with approved event-specific live tests.
### Collector source-generation integrity correction — 2026-12-25 09:13 UTC

- [x] Confirm read-only production DB/source and identify generation rotation plus unintended ingestion by the previous Collector implementation.
- [x] Fail closed on source-generation gaps; preserve prior generation/offset and reject direct gap-batch persistence.
- [x] Run isolated PostgreSQL Collector regressions (18 passed, 22 deselected), Ruff, and git diff --check.
- [x] Record the production impact without deleting or rewriting genuine Wazuh alert rows; verify no further ingest after restart.
- [ ] **BLOCKED:** obtain an approved, non-destructive cursor recovery plan for the now non-empty production state. Do not use the empty-state apply path, reset the checkpoint, or delete/import history.
- [ ] **NOT RUN:** new genuine FIM event chain, authenticated UAT continuation (the isolated tab is at /login), Narrator speech, and app-mediated VM lifecycle. M07–M14 remains NOT READY.
### Collector paused and gap recovery prepared — 2026-12-25 09:25 UTC

- [x] Disable the production Collector using the guarded helper; verify exact DB target and API health.
- [x] Add a separate read-only gap-rebaseline preflight and a guarded checkpoint-only apply path that preserves alert/quarantine data.
- [x] Dry-run the new preflight: 8,336 alerts + 2 quarantine rows preserved; latest stable EOF 7,512,427.
- [ ] **BLOCKED:** apply only after a fresh verified backup and explicit owner approval; rerun the source-stability guard under the Collector lock because source EOF can advance.
- [ ] **NOT RUN:** isolated authenticated UAT continuation, Narrator speech, fresh production FIM event/downstream chain, and owner-selected VM lifecycle. M07–M14 remains NOT READY.
- [x] Run the complete M07 PostgreSQL integration file after the rebaseline implementation: 43 passed, one existing warning; Ruff, Mypy and diff check passed.


### Revalidation and guarded backup — 2026-12-25 09:37 UTC

- [x] Confirm production Collector flag remains disabled, API health is HTTP 200, and UAT API/UI use loopback ports 8014/5177.
- [x] Verify isolated UAT read-only: `cyberlab_test`, schema `m12_test_164f760d21a644baa506437ee4b6ab8a`, revision `20261221_03`; distinct non-superuser runtime/migration roles.
- [x] CA-verified Wazuh Manager API reports Windows Agent 001 active; no Agent/Manager mutation occurred.
- [x] Owner signed in to isolated UAT and `/dashboard` renders; this is dashboard-only evidence.
- [x] Read-only gap rebaseline preflight is READY at EOF 7,540,972; 8,336 alerts and 2 quarantine rows preserved. Apply must repeat stability checks under lock.
- [x] Created Git-ignored production backup `logs/backups/cyberlab_pre_wazuh_gap_rebaseline_20261225T093729Z.dump`, verified 387 TOC entries and SHA-256 in recovery evidence.
- [ ] **BLOCKED:** no checkpoint apply until explicit owner approval; Collector remains disabled.
- [ ] **NOT RUN:** new production FIM chain, Narrator speech and owner-selected app-mediated VM lifecycle. M07–M14 remains NOT READY.

## UAT continuation — 2026-12-25 09:49 UTC

- [x] Opened and closed the authenticated isolated UAT Notification Center; live updates were connected and one UAT notification remained unread. No UAT or production notification state was changed.
- [ ] **NOT RUN:** actual Narrator speech; automation could not target Narrator and stopped before sending input to an unrelated Chrome window. Owner listening verification remains required.
- [ ] **BLOCKED:** production cursor checkpoint rebaseline; verified backup exists, but the precise checkpoint-only write still awaits explicit owner approval. Collector stays disabled.
- [ ] **BLOCKED:** app-mediated lifecycle; no exact VM/action has been selected, and one Dashboard sample shows 2.6 GB RAM available, below the 4 GiB stable-availability gate. No guest was started.
- [ ] **NOT RUN:** post-rebaseline genuine production FIM event chain. M07–M14 remains NOT READY; M15 is unopened.

- [x] Recheck official Wazuh 4.14 platform and resource requirements against the deployed Ubuntu guest and first-start disk evidence.
- [x] Confirm live Manager/Agent 4.14.11-1 and record that 4.14.12 is now listed as a newer patch; no upgrade performed.
- [ ] **NOT ESTABLISHED:** public docs reviewed do not state a per-patch 4.14.11 end-of-support date.

### Active M07–M14 goal revalidation — 2026-12-25 11:14 UTC

- [x] Reconfirm guarded production DB head/data aggregates, UI/API health, Wazuh Agent heartbeat and read-only cursor EOF; no production write or migration.
- [x] Record strict-pinned guest identity, volume, interfaces/routes, read-only alert mount and owner-provided host-only UFW evidence; record NAT egress gap.
- [x] Add isolated 390px responsive and Notifications Escape/focus evidence without changing unread state.
- [ ] **NOT RUN:** owner Narrator spoken-output assertion; AX tree is not speech evidence.
- [ ] **NOT RUN:** app-mediated lifecycle job. Exact safe VM/action is not selected and the latest one-sample RAM value is below the active three-sample ≥4 GiB start gate.
- [ ] **OPEN:** owner acceptance for M07–M14; no acceptance inferred and M15 remains unopened.
- [x] Refresh production read-only cursor/aggregate and CA-verified Agent status at 11:23 UTC; record the new EOF and active heartbeat without creating a marker.
- [x] **CORRECTED at 2027-01-02:** rules `5501/5502/5715` are PAM/SSH authentication or session events, not Manager status. They are not FIM evidence. Rule `554` with Wazuh `syscheck` groups is FIM evidence. See the current event classification slice and correction note in the live integration report.
- [x] Record host RAM/CPU/D: capacity for the future Wazuh 5.0 alternative; mark the additional guest infeasible at the current 2.71 GiB free-memory snapshot.
- [x] Verify the already-running Collector advanced to EOF and drained the observed source tail after the two-record read-only preflight.
- [x] Refresh read-only production cursor, Agent heartbeat, Manager/listener state and loopback health at 11:35 UTC; record the wildcard bind on 1515 separately from the host-only UFW rule.
- [x] Record Chrome activation failure without sending UI input; preserve earlier dated Browser UAT PASS evidence.
- [x] Classify the latest production alert window using a read-only target guard and safe metadata only; correct rule labels so PAM/SSH session events are distinct from Wazuh service status and FIM.
- [x] Recheck production cursor EOF and source tail without applying/resetting the cursor.
- [x] Verify current live-source catch-up; latest rows `5501/5502/5715` were authentication/session signals, not Wazuh service status or FIM.
- [x] Revalidate persisted genuine alert 8521 relationships and existing filtered CSV audit using read-only production queries; preserve the previous browser evidence without exporting again.
- [ ] **NOT RUN:** owner Narrator speech and app-mediated lifecycle; exact safe VM/action and the ≥4 GiB three-sample host gate remain required.
- [ ] **OPEN:** M07–M14 owner acceptance; do not start M15.
## 2026-12-25 17:34 UTC — UAT/live follow-up

- [x] Record owner-provided Manager restart, listener and host-only UFW screenshot evidence.
- [x] Verify the open UAT Dashboard shows five VM records and five linked assets in the isolated test environment.
- [ ] Keep Narrator speech, exact owner-selected VM/action for live lifecycle, and M07–M14 owner acceptance open; do not begin M15.
## 2026-12-25 17:38 UTC — pinned guest/Agent

- [x] Verify guest identity, storage, routes, listeners and read-only alert mount over strict pinned SSH.
- [x] Verify current Manager active/zero restarts and Windows Agent 001 active through the CA-configured read-only API.
- [ ] Keep NAT egress-isolation gap, Narrator speech, exact owner-selected lifecycle VM/action and owner acceptance open.
- [ ] Before any guest start, require an exact owner-selected VM and three consecutive host samples at ≥4 GiB available; the single UAT reading around 2.6 GB is insufficient.
## 2026-12-25 17:43 UTC — Wazuh release/security review

- [x] Confirm 4.14.12 release status and compare 5.0 architecture/sizing with the existing guest; preserve 4.14.11 deployment.
- [ ] Owner-run, read-only inspection of the live Manager `<ciphers>` value; do not infer or change it before inspection.

## 2026-12-25 17:49 UTC — Browser UAT and owner gates

- [x] Verify the current UAT endpoints and a read-only target guard; no data or app state was changed.
- [x] Record that physical Escape interrupted the browser automation before the isolated UAT URL loaded; no assertions or application writes were made.
- [ ] Finish Narrator listening check and select one safe VM plus one exact app-mediated lifecycle action; require three stable ≥4 GiB samples before any guest start.
- [ ] Obtain owner acceptance after remaining evidence is verified; do not open M15.

## 2026-12-25 17:56 UTC — finite resource snapshot

- [x] Record three available-RAM samples and CPU/storage data plus read-only hypervisor running inventory.
- [ ] Do not start a guest: all three RAM samples are below 4 GiB. Resume only after an exact owner-selected safe VM/action and a later qualifying sample set.

## 2026-12-25 18:00 UTC — production Wazuh refresh

- [x] Recheck production DB revision/loopback, health, Agent status, cursor and source tail using read-only probes.
- [ ] Keep the current-goal guest-start gate closed; no qualifying RAM samples or owner-selected lifecycle action yet.
- [ ] Complete owner-only Narrator and final acceptance gates; do not open M15.

## 2026-12-25 18:04 UTC — app/resource gate recheck

- [x] Confirm production/UAT loopback listeners and HTTP 200 health/root responses.
- [x] Record one finite three-sample host check and read-only VMware/VirtualBox running inventory.
- [ ] Keep VM lifecycle execution closed: available RAM is below 4 GiB in every sample; do not repeat sampling without an external resource-state change. Complete Narrator and owner acceptance gates.

## 2026-12-25 18:10 UTC — owner Narrator observation

- [x] Record owner report that Narrator spoke a label and Escape restored focus to Notifications on UAT.
- [ ] Record exact spoken labels/status; keep those individual assertions NOT VERIFIED until supplied.
- [ ] Keep live lifecycle closed while the ≥4 GiB RAM gate is unmet; obtain exact safe VM/action and final owner acceptance.

## 2026-12-25 18:12 UTC — Manager cipher evidence

- [x] Record the least-privilege SSH read result: guest ACL denies non-sudo access to the Manager configuration.
- [ ] Capture the `<ciphers>` line with interactive sudo, without changing configuration or file permissions.
## 2026-12-27 17:52 UTC — Simulation evidence ordering and timeline

- [x] Finish now selects the earliest confirmed Wazuh event by source `event_at`, independent of link insertion order; notification latency uses that event's earliest durable Notification.
- [x] API exposes persisted `notification_at` for linked alerts. UI loads and polls read-only candidates every 30 seconds for running sessions, retains explicit manager confirmation, and displays a chronological timeline for stored plan/start/alert/notification/link/end timestamps. Polling is serialized and stopped/cancelled on terminal session or unmount.
- [x] Regression coverage adds two confirmed alerts linked in reverse event order, per-alert notification timestamps, measured earliest-event latency, and a frontend chronology/manual-unknown case.
- [x] PostgreSQL regression `test_simulation_metadata_api_lifecycle_evidence_and_role_scope`: 1 passed on isolated `cyberlab_test`; full backend suite 192 passed + 13 subtests. Frontend suite 64/64, ESLint, full JSX/TypeScript typecheck, and Vite build (1,621 modules) PASS.
- [x] Ruff passes across `app` and `tests`; MyPy passes across all 95 backend source files. Final staged review covered exactly 15 intended paths; whitespace, credential, generated-artifact, and secret scan checks PASS.

## 2026-12-27 18:05 UTC — VMware graceful restart timeout correction

- [x] Live Start on owner-selected `Ubuntu 64-bit` completed and provider verification reported running.
- [x] Live Restart exposed a 30-second `vmrun stop ... soft` command timeout; a later read-only provider refresh positively observed stopped. The ambiguous job was closed as unconfirmed, with no retry.
- [x] Raise bounded lifecycle command timeout to 90 seconds (runner ceiling 120) and worker lease to 300 seconds; add regression guards and update operational/API test guidance.
- [x] M04 provider regression: 44 passed; PostgreSQL M05 restart/lease regressions: 4 passed; full backend regression: 194 passed + 13 subtests, 1 upstream deprecation warning.
- [x] Ruff `check app tests` and MyPy across 95 source files passed. Controlled production backend/frontend restart passed health and loopback UI readiness.
- [x] Live retest after the timeout fix: Start job `aac74526` succeeded `stopped → running` in 13.9s; graceful Restart job `31f2dc49` succeeded `running → running` in 47.6s; graceful Shut down job `677a451f` succeeded `running → stopped` in 41.8s. A final provider refresh confirmed the selected Ubuntu VM stopped.
- [x] Verified matching `vm.job.complete` and `vm.job.enqueue` audit records in the Admin UI. Only the owner-selected Ubuntu VM was power-cycled; the earlier uncertain job was not retried.
- [x] At 18:20 UTC Wazuh ingest was blocked while the Manager VM was off; this was resolved in the 18:26 UTC task below by starting only the previously approved guest and verifying a real alert.

## 2026-12-27 18:26 UTC — real Wazuh event ingest verified

- [x] Started only the previously approved `CyberLab-Wazuh` VM using the absolute VMware CLI and exact registered VMX; `vmrun list` verified that it is the only running guest.
- [x] Read-only Wazuh API verified Manager 4.14.11 and Windows Agent 001 active at 4.14.11. Production database guard passed for `cyberlab/public`, `cyberlab_app`, loopback; Collector checkpoint is healthy/no-gap and at EOF.
- [x] Created and retained one benign marker under the approved FIM test scope. New genuine alert `9053`, rule 554/level 5, was ingested from Agent 001 and shown in the production Alerts UI.
- [x] Confirmed no production policy is enabled; did not enable global incident/notification automation. The previously verified alert `8521` retains the historical downstream chain evidence.
- [ ] Exact Narrator spoken strings and owner acceptance remain open. No simulation evidence was fabricated from the FIM marker.

## 2026-12-27 18:31 UTC — live provider state synced

- [x] Refreshed inventory from the production Admin UI; the app recorded `inventory.sync` success and displayed Wazuh VM `Running` with available lifecycle actions.
- [x] Read-only production DB verification confirmed all five VM records have an asset link. Other provider observations remain consistent (three VMware VMs stopped; Kali suspended).
- [x] Reviewed Notifications without changing read state: two unread incident notifications are older than Alert `9053`; the new alert has no incident or direct notification under the intentionally disabled policies.
- [ ] Exact Narrator output and owner acceptance remain open.

## 2026-12-27 18:43 UTC — Kali VirtualBox resume

- [x] Fix VirtualBox saved-state resume to use `startvm <uuid> --type gui`; preserve `controlvm resume` for paused VMs and reject other states.
- [x] Add saved-state and paused-state regression tests; M04 hypervisor suite 46/46 and Ruff passed.
- [x] Restart project-tracked production services through the guarded script; startup verified the `cyberlab` target and loopback health/UI readiness.
- [x] Actual Kali job `ef40994a` succeeded from Suspended to Running in 25.9s; provider and audit confirmed success. Leave Kali running for the owner’s lab work. Prior pre-dispatch `incomplete_inventory` failure remains documented and was not retried.
- [ ] Manual Kali-to-Metasploitable2 validation is BLOCKED: read-only configs do not show a shared isolated segment (Kali VirtualBox host-only + NAT; target VMware NAT + private LAN Segment). No target power action, attack, or network change was made. Establishing a safe shared lab segment and confirming egress isolation is the remaining infrastructure step.
- [ ] Exact Narrator spoken strings and M07–M14 owner acceptance remain open; no M15 work.
- [x] Final backend regression after the correction: 196 passed + 13 subtests; MyPy passed on 95 source files. One upstream Starlette/httpx deprecation warning remains.
## 2026-12-28 02:13 +07 — đồng bộ trạng thái vận hành M00–M14

- [x] Giữ baseline M03–M06 **ACCEPTED**; source đang ở `feature/final-live-integration` tại `14dd780` và working tree sạch trước cập nhật tài liệu.
- [x] Bằng chứng sản phẩm đã có: inventory thật 5 VM/5 asset links; VMware Start/Restart/Shut down qua UI và Kali saved-state Resume có provider/job/audit verification; Wazuh Manager + Windows Agent đang có FIM event thật. Alert `8521` có Incident/Notification/Audit/CSV evidence; alert `9053` được ingest nhưng không gắn incident/notification do policy tắt.
- [x] Lab isolation đã tiến thêm: NAT link của Kali được lưu tắt qua reboot; NAT NIC của Ubuntu target đã tắt, chỉ còn VMnet1. Không có route/bridge/firewall thay đổi trong lượt này.
- [ ] Ubuntu target Agent và Kali→target simulation vẫn **BLOCKED**: target guest port 22 đã được xác nhận đóng; console login cần owner mở khóa desktop và đăng nhập trực tiếp. Hai host-only subnet của VirtualBox và VMware chưa có segment chung; không suy diễn connectivity.
- [ ] Sau khi có console: xác minh OS/arch/routes/listeners; cài package Wazuh Agent 4.14.11-1 đã hash-verified (hiện chỉ staged ngoài repo); chỉ mở Manager allowlist TCP 1514/1515 cho target `/32` nếu cần; xác minh heartbeat và tạo một FIM marker lành tính; sau đó mới chạy Simulation evidence-link trên alert thật.
- Không lặp regression: lần cuối source regression ngày 2026-12-27 gồm backend 196 passed + 13 subtests, frontend 64/64, M04 46/46, lint/typecheck/build, Ruff và MyPy PASS. Không có source change trong lần cập nhật này; không ghi production DB, đổi Wazuh/firewall hoặc power state VM.
- M07–M14 vẫn chờ owner nghiệm thu; M15 chưa mở.
- [x] Chốt recipient contract cho incident notifications: chỉ Admin/Analyst active, theo severity preference từng user; không fan-out tới Operator/Viewer. Existing PostgreSQL recipient test PASS; không claim live WebSocket toast receipt.
## 2026-12-28 — nối Alert, Incident và Audit bằng ID thực

- [x] Thêm exact-match `entity_id` vào Audit API/repository, giới hạn 128 ký tự; giữ nguyên permission `audit:read`, không đổi schema/migration.
- [x] Audit UI đọc deep link `entity_type`/`entity_id`, lọc các loại entity bảo mật và điều hướng an toàn từ audit row về Alert/Incident. Alert và Incident có link sang audit entity tương ứng, chỉ hiện khi có `audit:read`.
- [x] PostgreSQL integration trên `cyberlab_test`: bộ lọc entity ID chính xác và giới hạn độ dài PASS (1 test). Frontend security page tests 20/20, ESLint PASS, full frontend typecheck PASS, Ruff cho backend/test files PASS.
- [x] Khởi chạy runtime dự án đã dừng bằng `scripts/start.ps1`; OpenAPI có `entity_id`, frontend runtime đang phục vụ audit deep-link code.
- [x] Admin Browser UAT trên `cyberlab_test`: từ Alert #2408 mở form, tạo Incident #2, thấy liên kết Alert #2408 và Audit `security.incident.create`; read-only DB xác nhận đúng association, đúng một audit. Không ghi production DB.
## 2027-01-02 02:48 UTC — nối tạo incident từ alert

- [x] Alert detail có liên kết tạo incident chỉ khi user có `incidents:manage`; link truyền đúng `alert_id` sang form.
- [x] Incident form xác thực ID dương 32-bit, gửi `alert_id` trong API create và hiển thị lỗi API an toàn. Backend đã atomically tạo liên kết và audit theo contract hiện hữu; không đổi schema/migration.
- [x] PostgreSQL regression cô lập `test_agent_asset_and_incident_api_workflow_has_rbac_audit_and_validation`: 1 passed trên `cyberlab_test`, xác minh incident detail có đúng alert và có audit `security.incident.create`.
- [x] Frontend suite 67/67, ESLint, strict typecheck và Vite production build 1,622 modules PASS.
- [x] Admin UAT click-through cho Alert → Incident → Audit PASS trên schema test; Viewer/role browser gate chưa chạy trong lượt này.
- [ ] Cross-hypervisor lab acceptance vẫn BLOCKED theo topology đã xác minh; M07–M14 chưa được đánh dấu owner-accepted.
- [ ] **BLOCKED — Wazuh guest unavailable:** latest read-only `vmrun list` contains only `D:\Ubuntu\Ubuntu 64-bit.vmx`; host TCP/22 and TCP/1514 to the Wazuh guest are unreachable. The approved start script returned `VM_START=BLOCKED reason=Administrator_required` before starting a VM. Owner must run the exact start command in an elevated PowerShell, then the Manager/Agent and live event chain can be rechecked.
## 2027-01-02 03:12 UTC — khôi phục Wazuh guest, xác định blocker SFTP

- [x] Khởi động đúng VM `CyberLab-Wazuh` từ VMware Workstation theo phê duyệt trước; `vmrun list` xác nhận VM Wazuh và Ubuntu đang chạy. TCP/22, 1514, 1515 và 55000 đều reachable.
- [x] Wazuh API read-only xác nhận Agent `001` (`cyberlab-windows-host`) active, 4.14.11, last seen `2027-01-02T03:08:12Z`.
- [x] Dùng helper production có DB target guard để tạm dừng Collector: `cyberlab/public`, `cyberlab_app`, loopback; API health vẫn `ok`, flag `false`, frontend không restart.
- [ ] **BLOCKED — alerts SFTP mount:** production cursor read-only cho thấy `gap=true`, offset `75048`, observed size `0`; SFTP trả `FileNotFoundError`. Guest read-only inspection cho thấy mount unit `inactive`/`disabled`; không chạy cursor `--apply`, không ghi cursor hoặc bật Collector.
- [ ] Owner cần nhập sudo tại guest để chạy `systemctl start` cho mount chỉ đọc đã được duyệt; sau đó Codex sẽ xác minh mount `ro`, SFTP `alerts.json`, chạy lại cursor preflight và chỉ áp dụng khi đủ guard. Collector hiện đang tạm dừng.

## 2027-01-02 03:25 UTC — Wazuh recovery follow-up

- [x] Read-only SFTP bind mount is active and `ro`; boot auto-start remains disabled.
- [x] Gap rebaseline preflight and apply passed on the guarded production target. Existing 9,067 alerts and 2 quarantine rows were preserved; no historic source rows were imported. The Collector advisory lock was acquired during apply.
- [x] Production Collector re-enabled through the guarded helper; current cursor is healthy/no-gap at source EOF and 9,087 genuine alerts are stored.
- [x] One approved FIM marker generated genuine Alert `9081` (Windows Agent `001`, rule `554`, level `5`). No fixture or synthetic alert was used.
- [ ] New alert Dashboard/CSV browser evidence and its downstream Incident/Notification/Audit are not complete. The owner-approved temporary global level-5 auto-incident policy has not yet been activated because production browser is at `/login`; keep its enabled window limited to one new FIM event and disable it immediately. Do not infer these assertions from UAT or the older Alert `8521` evidence.

## 2027-01-02 — Wazuh event category correction and integration

- [x] Add conservative `security_event` / `system_status` / `unclassified` mapping from Wazuh rule ID/groups to API and CSV without schema migration.
- [x] Add backend PostgreSQL filter/CSV regression and frontend category controls; 5 backend targeted tests and 68 frontend tests PASS; ESLint, strict typecheck, build, Ruff and MyPy PASS.
- [x] Controlled restart verified production DB guard, loopback health, OpenAPI category filter and UI source. Read-only production aggregate: 9,083 security events and 4 status records; 5501/5502/5715 classified as authentication/session, 554 as FIM, 502/503 as Wazuh status.
- [x] Production Admin verified Alert 9081 and its filtered CSV/export audit. **Still NOT RUN:** incident/notification linkage for Alert 9081; it currently has no downstream record. Collector is paused pending the verified Wazuh source path.

## 2027-01-02 — Browser production và làm mới inventory

- [x] Admin production xác minh số lượng category trên Dashboard và deep link category bằng dữ liệu PostgreSQL thật.
- [x] Mở Alert 9081: Wazuh rule 554, level 5/medium, `security_event`, Windows Agent `cyberlab-windows-host`.
- [x] Xuất CSV Security alerts với filter security-event + medium; 42 dòng, gồm Alert 9081. Audit production ghi `report.export` thành công, `row_count=42`.
- [x] Làm mới VMware/VirtualBox inventory trong CyberLab UI: 5 bản ghi, 1 running, 4 stopped; 5 asset links. Không thao tác power VM.
- [ ] Alert 9081 chưa liên kết incident/notification. Bằng chứng full chain của Alert 8521 là riêng biệt, không gộp hai alert.
- [ ] Collector production vẫn paused vì SFTP của guest báo thiếu `alerts.json`; chưa chạy cursor `--apply` hoặc tạo event mới.
- [x] Thêm guarded cursor rebaseline cho checkpoint `degraded/source_unavailable`, giữ nguyên alerts/quarantine; toàn bộ PostgreSQL M07 security regression 49/49 PASS trên `cyberlab_test`, Ruff/MyPy PASS.
- [ ] Chạy live preflight mode `--rebaseline-after-source-unavailable` sau khi bind mount `ro` hoạt động và SFTP metadata thấy đúng file; chỉ `--apply` khi tất cả guard pass.
- [x] Cập nhật kịch bản demo theo dữ liệu production hiện tại, phân biệt Alert 9081 với chain lịch sử và ghi rõ gate Wazuh/Simulation còn mở.

## 2027-01-02 — Dashboard Wazuh category breakdown

- [x] Add API summary counts for security events, Wazuh service status, and unclassified source metadata; preserve role restriction for users without security-summary access.
- [x] Add Dashboard category chips and direct category links to Alerts; Alerts restores the category from its deep-link query.
- [x] Verify mixed FIM/status/unknown fixtures on isolated PostgreSQL; 5 targeted backend tests, 70 frontend tests, lint, strict typecheck, production build, Ruff and MyPy PASS.
- [x] Deploy with the project start/stop scripts; production health, loopback UI and OpenAPI schema pass. No schema migration or manual/fixture production database write.
- [ ] Browser UAT with a live Admin session remains NOT RUN; the production sign-in is ready at `http://127.0.0.1:5173/login`.

## 2027-01-02 21:36 +07 — production Wazuh event-chain completion

- [x] Owner-run SFTP bind mount is active and read-only; source visibility verified without changing the Manager file.
- [x] Cursor rebaseline preflight returned `READY`; apply passed its production target, source-generation, stable-EOF, advisory-lock and row-preservation guards. No old alert history was imported; existing alert and quarantine rows were preserved.
- [x] Guarded Collector enable verified `cyberlab/public`, `cyberlab_app`, loopback, health `ok`, and `COLLECTOR_FLAG=true`.
- [x] One approved genuine benign FIM marker produced Alert **9095** (Windows Agent `cyberlab-windows-host`, rule `554`, level 5). Production Dashboard, Alert detail, Incident **#3**, notification panel, audit, and filtered CSV were verified. Alerts CSV had 43 rows, contained Alert 9095 and had no raw JSON column.
- [x] Temporary one-shot global rule-level-5 auto-incident policy was disabled immediately after the event. Collector remains enabled. No migration, historical import, source-file edit/deletion, network change, or additional VM action.
- [ ] Kali-to-target isolation and genuine Simulation correlation remain NOT RUN/BLOCKED; exact Narrator speech text and owner acceptance remain open. M07–M14 is NOT READY; M03–M06 are ACCEPTED; M15 has not started. See `docs/reports/m11-m14/E-PROD-FIM-CHAIN-2027-01-02.md`.

## 2027-01-03 01:09 +07 — alert triage và notification refresh

- [x] Sửa PostgreSQL triage lock để chỉ khóa `security_alerts`, không khóa nullable Agent outer join.
- [x] Thêm test triage success, duplicate conflict và audit trên schema tạm của `cyberlab_test`.
- [x] Sửa notification refresh để một WebSocket invalidation đến trong lúc REST đang tải sẽ gây thêm một lần reconcile; panel giải thích alert chưa thành incident không tạo notification.
- [x] Backend PostgreSQL integration 50/50; frontend 71/71; Ruff, MyPy, ESLint, typecheck và build PASS.
- [ ] Chưa restart production backend: lệnh restart bị automatic command review chặn trước khi chạy. Production triage chưa được retest sau bản sửa; không thay đổi alert, policy, incident hay notification thật.
