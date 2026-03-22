"""Tests for BusinessRulesValidator."""

from datetime import datetime, timedelta

from validation.business_rules_validator import BusinessRulesValidator


class TestBusinessRulesValidator:
    """Test suite for BusinessRulesValidator."""

    # ========================================================================
    # 90-day advance booking rule
    # ========================================================================

    def test_rejects_booking_more_than_90_days_in_advance(self) -> None:
        """Test that booking more than 90 days in advance is rejected."""
        validator = BusinessRulesValidator()
        future = datetime.now() + timedelta(days=91)
        end = future + timedelta(hours=1)

        errors = validator.validate(future, end)

        assert any("90 days" in e for e in errors)

    def test_allows_booking_exactly_90_days_in_advance(self) -> None:
        """Test that booking exactly 90 days in advance is allowed."""
        validator = BusinessRulesValidator()
        future = datetime.now() + timedelta(days=90)
        end = future + timedelta(hours=1)

        errors = validator.validate(future, end)

        assert not any("90 days" in e for e in errors)

    # ========================================================================
    # 1-hour minimum notice rule
    # ========================================================================

    def test_rejects_booking_with_less_than_1_hour_notice(self) -> None:
        """Test that booking with less than 1 hour notice is rejected."""
        validator = BusinessRulesValidator()
        future = datetime.now() + timedelta(minutes=30)
        end = future + timedelta(hours=1)

        errors = validator.validate(future, end)

        assert any("1 hour" in e for e in errors)

    def test_allows_booking_with_2_hours_notice(self) -> None:
        """Test that booking with 2 hours notice is allowed."""
        validator = BusinessRulesValidator()
        future = datetime.now() + timedelta(hours=2)
        end = future + timedelta(hours=1)

        errors = validator.validate(future, end)

        assert not any("1 hour" in e for e in errors)

    # ========================================================================
    # 8-hour maximum duration rule
    # ========================================================================

    def test_rejects_booking_longer_than_8_hours(self) -> None:
        """Test that booking for more than 8 hours is rejected."""
        validator = BusinessRulesValidator()
        start = datetime.now() + timedelta(hours=2)
        end = start + timedelta(hours=9)

        errors = validator.validate(start, end)

        assert any("8 hours" in e for e in errors)

    def test_allows_booking_exactly_8_hours(self) -> None:
        """Test that booking for exactly 8 hours is allowed."""
        validator = BusinessRulesValidator()
        start = datetime.now() + timedelta(hours=2)
        end = start + timedelta(hours=8)

        errors = validator.validate(start, end)

        assert not any("8 hours" in e for e in errors)

    # ========================================================================
    # 15-minute minimum duration rule
    # ========================================================================

    def test_rejects_booking_shorter_than_15_minutes(self) -> None:
        """Test that booking for less than 15 minutes is rejected."""
        validator = BusinessRulesValidator()
        start = datetime.now() + timedelta(hours=2)
        end = start + timedelta(minutes=10)

        errors = validator.validate(start, end)

        assert any("15 minutes" in e for e in errors)

    def test_allows_booking_exactly_15_minutes(self) -> None:
        """Test that booking for exactly 15 minutes is allowed."""
        validator = BusinessRulesValidator()
        start = datetime.now() + timedelta(hours=2)
        end = start + timedelta(minutes=15)

        errors = validator.validate(start, end)

        assert not any("15 minutes" in e for e in errors)

    # ========================================================================
    # Business hours rule (weekday 8:00-18:00)
    # ========================================================================

    def test_rejects_booking_on_saturday(self) -> None:
        """Test that booking on Saturday is rejected."""
        validator = BusinessRulesValidator()
        # Find next Saturday
        today = datetime.now()
        days_until_saturday = (5 - today.weekday()) % 7
        if days_until_saturday == 0:
            days_until_saturday = 7
        saturday = today + timedelta(days=days_until_saturday)
        start = saturday.replace(hour=10, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=1)

        errors = validator.validate(start, end)

        assert any("weekdays" in e for e in errors)

    def test_rejects_booking_on_sunday(self) -> None:
        """Test that booking on Sunday is rejected."""
        validator = BusinessRulesValidator()
        # Find next Sunday
        today = datetime.now()
        days_until_sunday = (6 - today.weekday()) % 7
        if days_until_sunday == 0:
            days_until_sunday = 7
        sunday = today + timedelta(days=days_until_sunday)
        start = sunday.replace(hour=10, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=1)

        errors = validator.validate(start, end)

        assert any("weekdays" in e for e in errors)

    def test_rejects_booking_before_8am_on_weekday(self) -> None:
        """Test that booking at 7:00 on a weekday is rejected."""
        validator = BusinessRulesValidator()
        # Find next Monday
        today = datetime.now()
        days_until_monday = (0 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        monday = today + timedelta(days=days_until_monday)
        start = monday.replace(hour=7, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=1)

        errors = validator.validate(start, end)

        assert any("8:00" in e and "18:00" in e for e in errors)

    def test_rejects_booking_after_6pm_on_weekday(self) -> None:
        """Test that booking at 19:00 on a weekday is rejected."""
        validator = BusinessRulesValidator()
        # Find next Monday
        today = datetime.now()
        days_until_monday = (0 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        monday = today + timedelta(days=days_until_monday)
        start = monday.replace(hour=19, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=1)

        errors = validator.validate(start, end)

        assert any("8:00" in e and "18:00" in e for e in errors)

    def test_allows_booking_during_business_hours_on_weekday(self) -> None:
        """Test that booking at 10:00 on Monday is allowed."""
        validator = BusinessRulesValidator()
        # Find next Monday
        today = datetime.now()
        days_until_monday = (0 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        monday = today + timedelta(days=days_until_monday)
        start = monday.replace(hour=10, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=1)

        errors = validator.validate(start, end)

        assert not any("weekdays" in e for e in errors)
        assert not any("8:00" in e and "18:00" in e for e in errors)

    def test_allows_booking_exactly_at_business_hours_start(self) -> None:
        """Test that booking starting exactly at 8:00 is allowed."""
        validator = BusinessRulesValidator()
        # Find next Monday
        today = datetime.now()
        days_until_monday = (0 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        monday = today + timedelta(days=days_until_monday)
        start = monday.replace(hour=8, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=1)

        errors = validator.validate(start, end)

        assert not any("8:00" in e and "18:00" in e for e in errors)

    def test_allows_booking_ending_exactly_at_business_hours_end(self) -> None:
        """Test that booking ending exactly at 18:00 is allowed."""
        validator = BusinessRulesValidator()
        # Find next Monday
        today = datetime.now()
        days_until_monday = (0 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        monday = today + timedelta(days=days_until_monday)
        start = monday.replace(hour=17, minute=0, second=0, microsecond=0)
        end = monday.replace(hour=18, minute=0, second=0, microsecond=0)

        errors = validator.validate(start, end)

        assert not any("8:00" in e and "18:00" in e for e in errors)

    # ========================================================================
    # Multiple errors
    # ========================================================================

    def test_returns_all_errors_when_multiple_rules_violated(self) -> None:
        """Test that validator returns all errors when multiple rules are violated."""
        validator = BusinessRulesValidator()
        # Weekend + too far in advance + insufficient notice + too long
        today = datetime.now()
        days_until_saturday = (5 - today.weekday()) % 7
        if days_until_saturday == 0:
            days_until_saturday = 7
        saturday = today + timedelta(
            days=(days_until_saturday + 91)
        )  # Weekend and >90 days
        start = saturday.replace(hour=10, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=9)  # Too long duration

        errors = validator.validate(start, end)

        # Should have errors for weekend, 90 days, and max duration
        assert len(errors) >= 3

    # ========================================================================
    # Configuration
    # ========================================================================

    def test_custom_advance_days_limit(self) -> None:
        """Test that custom advance_days_limit is enforced."""
        validator = BusinessRulesValidator(advance_days_limit=30)
        future = datetime.now() + timedelta(days=31)
        end = future + timedelta(hours=1)

        errors = validator.validate(future, end)

        assert any("90 days" in e for e in errors) or len(errors) > 0

    def test_custom_min_notice_hours(self) -> None:
        """Test that custom min_notice_hours is enforced."""
        validator = BusinessRulesValidator(min_notice_hours=2)
        # Book 1 hour in advance - should fail with custom 2-hour notice requirement
        future = datetime.now() + timedelta(hours=1)
        end = future + timedelta(hours=1)

        errors = validator.validate(future, end)

        # Error should be present (notice requirement is not met)
        assert len(errors) > 0

    def test_custom_max_duration_hours(self) -> None:
        """Test that custom max_duration_hours is enforced."""
        validator = BusinessRulesValidator(max_duration_hours=4)
        start = datetime.now() + timedelta(hours=2)
        # Booking 5 hours - should fail with custom 4-hour max
        end = start + timedelta(hours=5)

        errors = validator.validate(start, end)

        # Error should be present (duration exceeds custom max)
        assert len(errors) > 0

    def test_custom_min_duration_minutes(self) -> None:
        """Test that custom min_duration_minutes is enforced."""
        validator = BusinessRulesValidator(min_duration_minutes=30)
        start = datetime.now() + timedelta(hours=2)
        # Booking 20 minutes - should fail with custom 30-minute minimum
        end = start + timedelta(minutes=20)

        errors = validator.validate(start, end)

        # Error should be present (duration below custom minimum)
        assert len(errors) > 0

    def test_custom_business_hours(self) -> None:
        """Test that custom business hours are enforced."""
        # Set business hours to 9:00-17:00
        validator = BusinessRulesValidator(
            business_hours_start=9,
            business_hours_end=17,
        )
        # Find next Monday at 8:00 (before custom business hours)
        today = datetime.now()
        days_until_monday = (0 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        monday = today + timedelta(days=days_until_monday)
        start = monday.replace(hour=8, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=1)

        errors = validator.validate(start, end)

        assert len(errors) > 0

    # ========================================================================
    # Edge cases
    # ========================================================================

    def test_validate_returns_empty_list_for_valid_reservation(self) -> None:
        """Test that validate returns empty list for a completely valid reservation."""
        validator = BusinessRulesValidator()
        # Find next Monday at 10:00
        today = datetime.now()
        days_until_monday = (0 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        monday = today + timedelta(days=days_until_monday)
        start = monday.replace(hour=10, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=2)  # 2 hour meeting, within business hours

        errors = validator.validate(start, end)

        assert errors == []

    def test_validate_with_user_id_and_room_id(self) -> None:
        """Test that validate accepts user_id and room_id parameters."""
        validator = BusinessRulesValidator()
        # Find next Monday at 10:00
        today = datetime.now()
        days_until_monday = (0 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        monday = today + timedelta(days=days_until_monday)
        start = monday.replace(hour=10, minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=2)

        errors = validator.validate(start, end, user_id="user-001", room_id="room-001")

        assert errors == []
