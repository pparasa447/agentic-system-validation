-- Export query results as CSV with metric,value columns. Requires FrameTimeline data.
SELECT 'frame_duration_ms' AS metric, dur / 1000000.0 AS value
FROM actual_frame_timeline_slice WHERE dur > 0;
