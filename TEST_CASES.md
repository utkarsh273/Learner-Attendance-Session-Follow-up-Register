# UI Test Cases

## Results

The 15 workflow checks below passed against a fresh temporary SQLite database. The live project database was not changed. Streamlit AppTest also rendered and clicked the batch report download control. Real-browser visual checks were not performed.

Use a test database or disposable copy of the app. Do not use real learner records for these checks.

## Test data

- Batch: `UI QA Batch`
- Learners: `UI QA Primary` and `UI QA Second`
- Sessions: six sessions in `UI QA Batch`, dated November 20 to 25, 2026
- Session timing: `09:00 AM`
- Trainer: `UI QA Trainer`
- Set the learner batch assignment date to November 1, 2026.

New learners start with **Active** status. The **Register a learner** form has no status field. Change a learner's status later in **Update learner status**.

## Test cases

### TC-01: Create a batch

**Steps**

1. Open the **Batches** page.
2. Enter `UI QA Batch` as the batch name.
3. Enter `09:00 AM` as the timing.
4. Set the start date to November 1, 2026.
5. Click **Create batch**.

**Expected result:** The batch appears in the batch directory.  
**Result:** PASS

### TC-02: Register the first learner

**Steps**

1. Open the **Learners** page and expand **Register a learner**.
2. Enter `UI QA Primary` and a unique test email address.
3. Select `UI QA Batch` as the initial batch.
4. Set the batch assignment date to November 1, 2026.
5. Click **Register learner**.

**Expected result:** The learner appears in the learner directory with **Active** status.  
**Result:** PASS

### TC-03: Register a second learner

**Steps**

1. Open the **Learners** page and expand **Register a learner**.
2. Enter `UI QA Second` and a different test email address.
3. Select `UI QA Batch` as the initial batch.
4. Set the batch assignment date to November 1, 2026.
5. Click **Register learner**.

**Expected result:** The second learner appears in the learner directory with a different learner ID and **Active** status.  
**Result:** PASS

### TC-04: Create six sessions

**Steps**

1. Open the **Sessions** page.
2. Create six sessions for `UI QA Batch`, one on each date from November 20 to 25, 2026.
3. Give each session a different topic, such as `UI QA Session 1` through `UI QA Session 6`.
4. Use `09:00 AM` for the timing and `UI QA Trainer` for the trainer.
5. Click **Create session** for each session.

**Expected result:** All six sessions appear in the session schedule.  
**Result:** PASS 

### TC-05: Record Present attendance

**Steps**

1. Open **Attendance** and select **Enter attendance**.
2. Select `UI QA Session 1` and `UI QA Primary`.
3. Select **Present**.
4. Click **Save attendance**.

**Expected result:** Present attendance is saved for the selected learner and session.  
**Result:** PASS

### TC-06: Record Absent attendance

**Steps**

1. In **Attendance → Enter attendance**, select `UI QA Primary`.
2. Record **Absent** for `UI QA Session 2`, `UI QA Session 3`, and `UI QA Session 4`.

**Expected result:** Each absence is saved for the correct session.  
**Result:** PASS

### TC-07: Record other allowed attendance statuses

**Steps**

1. Record **Late** for `UI QA Primary` in `UI QA Session 5`.
2. Record **Excused** for `UI QA Primary` in `UI QA Session 6`.
3. Record **Present** for `UI QA Second` in sessions 1, 2, and 3.

**Expected result:** Late, Excused, and Present attendance records are saved.  
**Result:** PASS 

### TC-08: Prevent duplicate attendance

**Steps**

1. Open **Attendance → Enter attendance**.
2. Select `UI QA Session 1` and `UI QA Primary` again.
3. Try to save another attendance record for the same learner and session.

**Expected result:** The app rejects the duplicate and shows that attendance was already recorded.  
**Result:** PASS

### TC-09: Update an attendance record

**Steps**

1. Open **Attendance → Update a record**.
2. Select `UI QA Second` in `UI QA Session 1`.
3. Change the status from **Present** to **Late**.
4. Click **Update attendance**.

**Expected result:** The existing record changes to Late. No duplicate row is created.  
**Result:** PASS

### TC-10: Exclude a withdrawn learner from later sessions

**Steps**

1. Open the **Learners** page and select `UI QA Second` under **Update learner status**.
2. Set the status to **Withdrawn** and the withdrawal date to November 23, 2026.
3. Click **Save learner status**.
4. Open **Attendance → Enter attendance** and select `UI QA Session 3`, dated November 22.
5. Check that `UI QA Second` is available for that session.
6. Select `UI QA Session 4`, dated November 23, and check the learner options.
7. Check the attendance history for the records saved before withdrawal.

**Expected result:** The learner is available before the withdrawal date, is not offered on or after that date, and saved attendance history remains.  
**Result:** PASS 

### TC-11: Identify three consecutive absences

**Steps**

1. Open **Sessions**.
2. For sessions 1 to 4, set the session status to **Completed**, save the changes, and click **Finalize attendance**.
3. Open **Reports & follow-ups → Learner history**.
4. Select `UI QA Primary`.

**Expected result:** The report shows three consecutive absences for `UI QA Primary`. A follow-up is created when the third absence is finalized.  
**Result:** PASS 

### TC-12: Show the batch-wise follow-up list

**Steps**

1. Open **Reports & follow-ups → Follow-up list**.
2. Select `UI QA Batch` under **Follow-ups for batch**.
3. Check the active absence follow-up report.

**Expected result:** The report lists the follow-up for `UI QA Primary` and `UI QA Batch`.  
**Result:** PASS 

### TC-13: Calculate attendance percentage

**Steps**

1. On **Sessions**, mark sessions 5 and 6 as **Completed**, save each session, and finalize attendance.
2. Open **Reports & follow-ups → Learner history**.
3. Select `UI QA Primary` and check the attendance percentage.

**Expected result:** The percentage is 40.0%. Present and Late count as attended; Excused is excluded from the total.  
**Result:** PASS 

### TC-14: Check records after refresh

**Steps**

1. Refresh the browser tab.
2. Open the **Learners**, **Sessions**, and **Attendance** pages.
3. Check the test records created earlier.

**Expected result:** The saved learners, sessions, and attendance records are still present after refresh.  
**Result:** PASS

### TC-15: Export attendance reports

**Steps**

1. Open **Attendance → CSV import / export**.
2. Click **Prepare attendance export**, then download `attendance.csv`.
3. Open **Reports & follow-ups → Batch summary** and select `UI QA Batch`.
4. Click **Download batch report CSV**.

**Expected result:** Both CSV downloads are available and contain the matching test records.  
**Result:** PASS 
