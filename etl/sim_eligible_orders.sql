-- Story 1.5: which orders get a simulated dose history.
-- Active, scheduled (not PRN, interval parsed) orders for living patients.
SELECT mr.request_id,
       mr.patient_id,
       mr.med_code,
       mr.med_display,
       mr.authored_on,
       mr.frequency_hours
FROM medication_request AS mr
JOIN patient AS p ON p.patient_id = mr.patient_id
WHERE p.deceased = 0
  AND mr.status = 'active'
  AND mr.as_needed = 0
  AND mr.frequency_hours IS NOT NULL
ORDER BY mr.request_id;
