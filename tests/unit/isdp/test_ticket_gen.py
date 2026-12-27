"""Tests for ISDP Ticket-Gen service (templates + validation)."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

TICKET_GEN_DIR = Path(__file__).resolve().parents[3] / "services" / "isdp" / "ticket-gen"
sys.path.insert(0, str(TICKET_GEN_DIR))

from template_engine import TemplateEngine, TemplateError  # noqa: E402
from ticket_generator import (Ticket, TicketGenerator,  # noqa: E402
                              TicketNumberGenerator, TicketType)
from validator import TicketValidator  # noqa: E402


class TestTemplateEngine:
    def test_variable_substitution_and_filters(self):
        engine = TemplateEngine(strict_mode=True)
        template = "Hello {{name|upper}}, date={{d|date:'%Y-%m-%d'}}"
        rendered = engine.render(template, {"name": "grid", "d": "2026-01-04T00:00:00"})
        assert rendered == "Hello GRID, date=2026-01-04"

    def test_conditionals_and_loops(self):
        engine = TemplateEngine(strict_mode=True)
        template = "{% if ok %}YES{% else %}NO{% endif %}::{% for x in xs %}{{x}} {% endfor %}"
        rendered = engine.render(template, {"ok": True, "xs": ["a", "b"]})
        assert rendered.strip() == "YES::a b"

    def test_undefined_variable_raises_in_strict_mode(self):
        engine = TemplateEngine(strict_mode=True)
        with pytest.raises(TemplateError, match="Undefined variable"):
            engine.render("{{missing}}", {})


class TestTicketNumberGenerator:
    def test_generate_and_parse(self):
        gen = TicketNumberGenerator()
        number = gen.generate(TicketType.OPERATION, year=2026, sequence=12)
        assert number == "OP-2026-000012"
        t, year, seq = gen.parse(number)
        assert t == TicketType.OPERATION
        assert year == 2026
        assert seq == 12


class TestTicketValidation:
    def test_ticket_model_renumbers_steps(self):
        ticket = Ticket(
            ticket_number="OP-2026-000001",
            ticket_type=TicketType.OPERATION,
            title="Test operation ticket",
            operator_name="Alice",
            supervisor_name="Bob",
            equipment_name="断路器",
            steps=[
                {"step_number": 10, "content": "Step A"},
                {"step_number": 99, "content": "Step B"},
            ],
        )
        assert [s.step_number for s in ticket.steps] == [1, 2]

    def test_ticket_validator_accepts_basic_ticket(self):
        generator = TicketGenerator()
        ticket = generator.generate(
            ticket_type=TicketType.OPERATION,
            data={
                "title": "Test operation ticket",
                "operator_name": "Alice",
                "supervisor_name": "Bob",
                "equipment_name": "断路器",
                "effective_time": datetime.now(),
                "expiry_time": datetime.now() + timedelta(hours=1),
            },
        )
        validator = TicketValidator()
        result = validator.validate(ticket)
        assert result.ticket_id == ticket.id
        assert result.is_valid is True

    def test_ticket_validator_rejects_bad_ticket_number(self):
        ticket = Ticket(
            ticket_number="BAD-NUMBER",
            ticket_type=TicketType.OPERATION,
            title="Test operation ticket",
            operator_name="Alice",
            supervisor_name="Bob",
            equipment_name="断路器",
        )
        validator = TicketValidator()
        result = validator.validate(ticket)
        assert result.is_valid is False
