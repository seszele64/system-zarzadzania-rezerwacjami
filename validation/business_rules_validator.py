"""Business rules validator for reservation system.

This module provides validation of reservation requests against
configurable business rules including advance booking limits,
duration constraints, and business hours restrictions.
"""

from __future__ import annotations

from datetime import datetime, timedelta


class BusinessRulesValidator:
    """Validator for reservation business rules.

    This class validates reservation requests against configurable
    business rules and returns all validation errors found (not fail-fast).

    Attributes:
        advance_days_limit: Maximum days in advance a reservation can be made.
        min_notice_hours: Minimum hours in advance a reservation must be made.
        max_duration_hours: Maximum duration of a reservation in hours.
        min_duration_minutes: Minimum duration of a reservation in minutes.
        business_hours_start: Start hour of business hours (0-23).
        business_hours_end: End hour of business hours (0-23).

    Example:
        >>> from datetime import datetime, timedelta
        >>> validator = BusinessRulesValidator()
        >>> # Valid reservation
        >>> start = datetime.now() + timedelta(hours=2)
        >>> end = start + timedelta(hours=1)
        >>> errors = validator.validate(start, end)
        >>> len(errors)
        0
    """

    def __init__(
        self,
        advance_days_limit: int = 90,
        min_notice_hours: int = 1,
        max_duration_hours: int = 8,
        min_duration_minutes: int = 15,
        business_hours_start: int = 8,
        business_hours_end: int = 18,
    ) -> None:
        """Initialize the validator with configurable rule parameters.

        Args:
            advance_days_limit: Maximum days in advance (default 90).
            min_notice_hours: Minimum notice in hours (default 1).
            max_duration_hours: Maximum duration in hours (default 8).
            min_duration_minutes: Minimum duration in minutes (default 15).
            business_hours_start: Business hours start hour (default 8).
            business_hours_end: Business hours end hour (default 18).
        """
        self.advance_days_limit = advance_days_limit
        self.min_notice_hours = min_notice_hours
        self.max_duration_hours = max_duration_hours
        self.min_duration_minutes = min_duration_minutes
        self.business_hours_start = business_hours_start
        self.business_hours_end = business_hours_end

    def validate(
        self,
        start_time: datetime,
        end_time: datetime,
        user_id: str | None = None,
        room_id: str | None = None,
    ) -> list[str]:
        """Validate a reservation against all business rules.

        Checks the reservation against all configured business rules
        and returns a list of all validation errors found. An empty
        list means the reservation is valid.

        Args:
            start_time: The start time of the reservation.
            end_time: The end time of the reservation.
            user_id: Optional user identifier (not used in validation).
            room_id: Optional room identifier (not used in validation).

        Returns:
            A list of error messages. Empty list if all validations pass.

        Example:
            >>> from datetime import datetime, timedelta
            >>> validator = BusinessRulesValidator()
            >>> start = datetime.now() + timedelta(hours=2)
            >>> end = start + timedelta(hours=1)
            >>> errors = validator.validate(start, end)
            >>> print(errors)  # Empty if valid
            []
        """
        errors: list[str] = []

        # Check 90-day advance booking rule
        errors.extend(self._check_advance_booking_rule(start_time))

        # Check 1-hour minimum notice rule
        errors.extend(self._check_minimum_notice_rule(start_time))

        # Check 8-hour maximum duration rule
        errors.extend(self._check_max_duration_rule(start_time, end_time))

        # Check 15-minute minimum duration rule
        errors.extend(self._check_min_duration_rule(start_time, end_time))

        # Check business hours rule (weekday 8:00-18:00)
        errors.extend(self._check_business_hours_rule(start_time, end_time))

        # Remove duplicate error messages while preserving order
        return list(dict.fromkeys(errors))

    def _check_advance_booking_rule(self, start_time: datetime) -> list[str]:
        """Check that reservation is not more than advance_days_limit in the future.

        Args:
            start_time: The start time to check.

        Returns:
            List containing error message if rule is violated.
        """
        errors: list[str] = []
        max_advance = datetime.now() + timedelta(days=self.advance_days_limit)
        if start_time > max_advance:
            errors.append(
                f"Cannot book more than {self.advance_days_limit} days in advance"
            )
        return errors

    def _check_minimum_notice_rule(self, start_time: datetime) -> list[str]:
        """Check that reservation has at least min_notice_hours of advance notice.

        Args:
            start_time: The start time to check.

        Returns:
            List containing error message if rule is violated.
        """
        errors: list[str] = []
        min_notice_time = datetime.now() + timedelta(hours=self.min_notice_hours)
        if start_time < min_notice_time:
            errors.append(
                f"Must book at least {self.min_notice_hours} hour(s) in advance"
            )
        return errors

    def _check_max_duration_rule(
        self,
        start_time: datetime,
        end_time: datetime,
    ) -> list[str]:
        """Check that reservation duration does not exceed max_duration_hours.

        Args:
            start_time: The start time of the reservation.
            end_time: The end time of the reservation.

        Returns:
            List containing error message if rule is violated.
        """
        errors: list[str] = []
        duration = end_time - start_time
        max_duration = timedelta(hours=self.max_duration_hours)
        if duration > max_duration:
            errors.append(
                f"Maximum reservation duration is {self.max_duration_hours} hours"
            )
        return errors

    def _check_min_duration_rule(
        self,
        start_time: datetime,
        end_time: datetime,
    ) -> list[str]:
        """Check that reservation duration meets min_duration_minutes.

        Args:
            start_time: The start time of the reservation.
            end_time: The end time of the reservation.

        Returns:
            List containing error message if rule is violated.
        """
        errors: list[str] = []
        duration = end_time - start_time
        min_duration = timedelta(minutes=self.min_duration_minutes)
        if duration < min_duration:
            errors.append(
                f"Minimum reservation duration is {self.min_duration_minutes} minutes"
            )
        return errors

    def _check_business_hours_rule(
        self,
        start_time: datetime,
        end_time: datetime,
    ) -> list[str]:
        """Check that reservation is within business hours on weekdays.

        Business hours are defined as between business_hours_start
        and business_hours_end on Monday through Friday (weekdays).

        Args:
            start_time: The start time of the reservation.
            end_time: The end time of the reservation.

        Returns:
            List containing error message if rule is violated.
        """
        errors: list[str] = []

        # Check that start and end are on weekdays (Monday=0 to Friday=4)
        if start_time.weekday() >= 5:  # Saturday=5, Sunday=6
            errors.append(
                "Reservations only allowed between "
                f"{self.business_hours_start}:00 and "
                f"{self.business_hours_end}:00 on weekdays"
            )
            return errors

        if end_time.weekday() >= 5:
            errors.append(
                "Reservations only allowed between "
                f"{self.business_hours_start}:00 and "
                f"{self.business_hours_end}:00 on weekdays"
            )
            return errors

        # Check start time is within business hours
        start_hour = start_time.hour
        if (
            start_hour < self.business_hours_start
            or start_hour >= self.business_hours_end
        ):
            errors.append(
                "Reservations only allowed between "
                f"{self.business_hours_start}:00 and "
                f"{self.business_hours_end}:00 on weekdays"
            )

        # Check end time is within business hours
        # End time can be exactly at business_hours_end (e.g., 18:00) but not after
        end_hour = end_time.hour
        end_minute = end_time.minute
        if end_hour < self.business_hours_start:
            errors.append(
                "Reservations only allowed between "
                f"{self.business_hours_start}:00 and "
                f"{self.business_hours_end}:00 on weekdays"
            )
        elif end_hour == self.business_hours_end and end_minute > 0:
            # End time exceeds business hours (e.g., 18:30 exceeds 18:00)
            errors.append(
                "Reservations only allowed between "
                f"{self.business_hours_start}:00 and "
                f"{self.business_hours_end}:00 on weekdays"
            )
        elif end_hour > self.business_hours_end:
            errors.append(
                "Reservations only allowed between "
                f"{self.business_hours_start}:00 and "
                f"{self.business_hours_end}:00 on weekdays"
            )

        return errors
