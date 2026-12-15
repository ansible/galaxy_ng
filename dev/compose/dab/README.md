# Django Ansible Base specific scripts and artifacts


## schedule_resource_sync.sh

Script will schedule a periodic resource sync when the stack is started with
`RESOURCE_SERVER_SYNC_ENABLED` settings set to true. The interval comes from
DAB's `RESOURCE_SYNC_INTERVAL_SECONDS` (default 900).
