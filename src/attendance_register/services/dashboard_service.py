from attendance_register.repositories.learner_repository import list_learners
from attendance_register.repositories.batch_repository import list_batches
from attendance_register.repositories.attendance_repository import list_attendance

def create_learner_dict()->dict:
    """Builds learner counts for the dashboard.

    Args:
        None.

    Returns:
        dict: The generated ID of the created record.
    """
    active_learners = 0
    learners_on_hold = 0
    learners_withdrawn = 0
    learners_completed = 0
    
    learners  = list_learners()

    total_learners = len(learners)
    
    for learner in learners:
        if learner.learner_status == "Active":
            active_learners+=1
        elif learner.learner_status == "On Hold":
            learners_on_hold+=1
        elif learner.learner_status == "Withdrawn":
            learners_withdrawn+=1
        else:
            learners_completed+=1
    
    return {
        "total": total_learners,
        "active":active_learners,
        "on_hold":learners_on_hold,
        "withdrawn":learners_withdrawn,
        "completed":learners_completed
    }

def create_batches_dict()->dict:
    """Builds batch counts for the dashboard.

    Args:
        None.

    Returns:
        dict: The generated ID of the created record.
    """
    active_batches = 0
    batches_on_hold = 0
    batches_completed = 0
    
    batches = list_batches()

    total_batches = len(batches)
    for batch in batches:
            if batch.batch_status == "Active":
                active_batches+=1
            elif batch.batch_status == "On Hold":
                batches_on_hold+=1
            else:
                batches_completed+=1
    
    return {
        "total": total_batches,
        "active":active_batches,
        "on_hold":batches_on_hold,
        "completed":batches_completed
    }

def create_attendance_dict()->dict:
    """Builds attendance status counts for the dashboard.

    Args:
        None.

    Returns:
        dict: The generated ID of the created record.
    """
    present_count = 0
    absent_count = 0
    late_count = 0
    excused_count = 0
    
    attendance_list = list_attendance()

    for attendance in attendance_list:
        if attendance.attendance_status == "Present":
            present_count+=1
        elif attendance.attendance_status == "Absent":
            absent_count+=1
        elif attendance.attendance_status == "Late":
            late_count+=1
        else:
            excused_count+=1

    return {
        "total":len(attendance_list),
        "present":present_count,
        "absent":absent_count,
        "late":late_count,
        "excused":excused_count
    }

def get_dashboard_summary()->dict:
    """Collects learner, batch, and attendance counts for the dashboard.

    Args:
        None.

    Returns:
        dict: A dictionary containing the calculated summary or report fields.
    """
    return {
        "learners":create_learner_dict(),
        "batches": create_batches_dict(),
        "attendance": create_attendance_dict()
    }
