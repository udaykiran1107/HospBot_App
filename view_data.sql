-- View all appointments
SELECT 
    id as "Appointment ID",
    doctor_name as "Doctor",
    department as "Department",
    appointment_date as "Date",
    appointment_time as "Time",
    patient_name as "Patient Name",
    phn_number as "Phone Number",
    created_at as "Created At"
FROM appointments
ORDER BY appointment_date DESC, appointment_time DESC;

-- Separator
SELECT '---' as "---", '---' as "---", '---' as "---";

-- View chat history (last 20 messages)
SELECT 
    session_id as "Session ID",
    user_input as "User Message",
    bot_response as "Bot Response",
    timestamp as "Time"
FROM chat_memory
ORDER BY timestamp DESC
LIMIT 20;

-- Separator
SELECT '---' as "---", '---' as "---";

-- Summary statistics
SELECT 
    'Total Appointments' as "Metric",
    COUNT(*)::text as "Count"
FROM appointments
UNION ALL
SELECT 
    'Total Chat Messages',
    COUNT(*)::text
FROM chat_memory
UNION ALL
SELECT 
    'Unique Patients',
    COUNT(DISTINCT patient_name)::text
FROM appointments;
