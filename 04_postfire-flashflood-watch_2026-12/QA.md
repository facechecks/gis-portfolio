# QA.md — Post-fire Flash-flood Watch

## Planned checks
1. Cache reproducibility — saved fetch script; re-run byte-stable outputs.
2. Gage selection — chosen gages inside/adjacent to fire-impacted watersheds
   (verify watershed membership, not just bbox proximity).
3. Exceedance stats — synthetic validation: inject known extreme into a
   synthetic series, confirm exceedance flags + return-period math.
4. Report/map QA — visual eyeball; numbers in report == stats computed here.
5. Provenance — every cached file lists source + fetch timestamp; no live
   fetch at render time.
