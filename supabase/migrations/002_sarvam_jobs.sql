-- Resume Batch jobs without paying twice, and allow verse-audio job refs.

alter table answers add column if not exists sarvam_job_id text;

alter table jobs add column if not exists run_after timestamptz;

alter table jobs alter column ref_id type text using ref_id::text;
