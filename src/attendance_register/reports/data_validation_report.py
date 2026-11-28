
def build_data_validation_report(rows_checked: int,errors: list[dict]) -> dict:
    """Builds a summary report from checked rows and validation errors.

    Args:
        rows_checked (int): Value for rows checked.
        errors (list[dict]): Value for errors.

    Returns:
        dict: A dictionary containing the calculated summary or report fields.
    """
    invalid_row_numbers = {error['row_number'] for error in errors if error['row_number'] is not None}
    invalid_rows = len(invalid_row_numbers)
    valid_rows = rows_checked - invalid_rows
    return{
        "rows_checked":rows_checked,
        "valid_rows":valid_rows,
        "invalid_rows":invalid_rows,
        "errors":errors
    }