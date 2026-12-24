-- Counter samples, not time-weighted residency. cpufreq counters are typically kHz.
SELECT 'cpu_freq_mhz' AS metric, c.value / 1000.0 AS value
FROM counter c JOIN cpu_counter_track t ON c.track_id = t.id
WHERE t.name = 'cpufreq';
