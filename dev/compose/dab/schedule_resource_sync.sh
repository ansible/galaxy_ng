#!/usr/bin/env bash

if [ "$PULP_RESOURCE_SERVER_SYNC_ENABLED" = "true" ]; then
    # Interval from DAB RESOURCE_SYNC_INTERVAL_SECONDS (default 900).
    pulpcore-manager task-scheduler --id dab_sync --path "galaxy_ng.app.tasks.resource_sync.run";
else
    echo 'Resource Sync is Disabled.';
fi
