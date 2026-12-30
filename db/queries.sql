-- Demo query 1: tomorrow's schedule by technician
SELECT t.name AS technician, f.slot_start, f.customer, f.visit_id, f.reason
FROM final_schedule f
JOIN technicians t ON t.id = f.technician_id
WHERE f.slot_start::date = CURRENT_DATE + 1
ORDER BY t.name, f.slot_start;

-- Demo query 2: call outcomes summary (incl. wrong key / no answer)
SELECT status, COUNT(*) FROM call_responses GROUP BY status ORDER BY 2 DESC;
