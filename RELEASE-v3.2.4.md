# BF4 Server Watcher v3.2.4 — PC spectator and commander rosters

Date: 2026-11-30

## Changes

PC servers now include named **SPECTATORS** and **COMMANDERS** sections below the team rosters in persistent Discord player lists, `!status <server> players`, and `/status server` Mobile/Wide. These sections appear only when BFLIST identifies at least one such participant. Counts represent unique names, not occupied slots.

BFLIST `players[].type` explicitly distinguishes normal players (`0`), spectators (`1`), and commanders (`2`). When `type` is absent, the matching `typeLabel` is accepted. A non-special numeric type is never overridden by a conflicting label. Active-team rosters still contain type-0 players only and their player counts remain unchanged.

This feature reuses the existing PC BFLIST query and 15-second cache. It does not change API polling, Keeper fallback, console rosters, worker leadership, data persistence, or the database schema.

## Verification

- Static syntax compilation of `serverwatcher.py`.
- 69 isolated/non-database regression tests passing, including six new role-handling tests.
- A separate DB-backed Discord integration test requires a populated test schema and was not counted as passing.
- Live AAA (`28773abe-e620-4d36-9512-c6f4b128f0ad`) BFLIST response verified to contain three explicitly typed spectator records.

## Deployment

No Alembic migration. Build the image from this commit, stage one worker canary, verify the rendered list and leadership, then roll through the remaining fleet. Avoid using the old `/opt/bf4-serverwatcher` source directories as deployment inputs; they predate the v3.2.3 images.
