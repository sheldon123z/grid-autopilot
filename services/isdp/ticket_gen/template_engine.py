"""
Template Engine for Ticket Generation.

Provides template rendering capabilities including variable substitution,
conditional sections, and format validation.
"""

import re
from collections.abc import Callable
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class TemplateVariable(BaseModel):
    """Definition of a template variable."""

    name: str = Field(..., description="Variable name")
    value: Any = Field(default=None, description="Variable value")
    formatter: str | None = Field(default=None, description="Format specification")


class ConditionalSection(BaseModel):
    """Definition of a conditional template section."""

    condition: str = Field(..., description="Condition expression")
    content: str = Field(..., description="Content to render if condition is true")
    else_content: str | None = Field(default=None, description="Content if condition is false")


class TemplateError(Exception):
    """Custom exception for template errors."""

    pass


class TemplateEngine:
    """
    Template engine for rendering ticket templates.

    Supports:
    - Variable substitution: {{variable_name}}
    - Conditional sections: {% if condition %}...{% endif %}
    - Loops: {% for item in items %}...{% endfor %}
    - Filters: {{variable|filter}}
    - Date formatting: {{date|date:'%Y-%m-%d'}}
    """

    # Regex patterns for template parsing
    VARIABLE_PATTERN = re.compile(
        r'\{\{\s*(\w+)(?:\s*\|\s*(\w+)(?::\s*[\'"]([^"\']+)[\'"])?)?\s*\}\}'
    )
    CONDITIONAL_PATTERN = re.compile(
        r"\{%\s*if\s+(\w+)\s*%\}(.*?)(?:\{%\s*else\s*%\}(.*?))?\{%\s*endif\s*%\}", re.DOTALL
    )
    LOOP_PATTERN = re.compile(
        r"\{%\s*for\s+(\w+)\s+in\s+(\w+)\s*%\}(.*?)\{%\s*endfor\s*%\}", re.DOTALL
    )
    COMMENT_PATTERN = re.compile(r"\{#.*?#\}", re.DOTALL)

    def __init__(self, strict_mode: bool = True):
        """
        Initialize the template engine.

        Args:
            strict_mode: If True, raise error on undefined variables
        """
        self.strict_mode = strict_mode
        self._filters: dict[str, Callable] = {}
        self._register_default_filters()

    def _register_default_filters(self) -> None:
        """Register default template filters."""
        self._filters = {
            "upper": lambda x: str(x).upper(),
            "lower": lambda x: str(x).lower(),
            "title": lambda x: str(x).title(),
            "strip": lambda x: str(x).strip(),
            "default": lambda x, d="": x if x else d,
            "date": self._format_date,
            "datetime": self._format_datetime,
            "time": self._format_time,
            "number": self._format_number,
            "currency": self._format_currency,
            "yesno": lambda x: "是" if x else "否",
            "check": lambda x: "[V]" if x else "[ ]",
            "nl2br": lambda x: str(x).replace("\n", "<br>"),
            "truncate": self._truncate,
        }

    def register_filter(self, name: str, func: Callable) -> None:
        """
        Register a custom filter.

        Args:
            name: Filter name
            func: Filter function
        """
        self._filters[name] = func

    def _format_date(self, value: Any, format_str: str = "%Y-%m-%d") -> str:
        """Format a date value."""
        if value is None:
            return ""
        if isinstance(value, str):
            try:
                value = datetime.fromisoformat(value)
            except ValueError:
                return value
        if isinstance(value, datetime):
            return value.strftime(format_str)
        return str(value)

    def _format_datetime(self, value: Any, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
        """Format a datetime value."""
        return self._format_date(value, format_str)

    def _format_time(self, value: Any, format_str: str = "%H:%M:%S") -> str:
        """Format a time value."""
        return self._format_date(value, format_str)

    def _format_number(self, value: Any, decimals: int = 2) -> str:
        """Format a number with specified decimal places."""
        if value is None:
            return ""
        try:
            return f"{float(value):.{decimals}f}"
        except (ValueError, TypeError):
            return str(value)

    def _format_currency(self, value: Any, symbol: str = "¥") -> str:
        """Format a currency value."""
        if value is None:
            return ""
        try:
            return f"{symbol}{float(value):,.2f}"
        except (ValueError, TypeError):
            return str(value)

    def _truncate(self, value: Any, length: int = 50) -> str:
        """Truncate text to specified length."""
        text = str(value)
        if len(text) <= length:
            return text
        return text[: length - 3] + "..."

    def _apply_filter(self, value: Any, filter_name: str, filter_arg: str | None = None) -> Any:
        """Apply a filter to a value."""
        if filter_name not in self._filters:
            if self.strict_mode:
                raise TemplateError(f"Unknown filter: {filter_name}")
            return value

        filter_func = self._filters[filter_name]
        try:
            if filter_arg:
                return filter_func(value, filter_arg)
            return filter_func(value)
        except Exception as e:
            if self.strict_mode:
                raise TemplateError(f"Filter error: {filter_name} - {str(e)}")
            return value

    def _substitute_variables(self, template: str, context: dict[str, Any]) -> str:
        """Substitute variables in template with values from context."""

        def replace_var(match: re.Match) -> str:
            var_name = match.group(1)
            filter_name = match.group(2)
            filter_arg = match.group(3)

            if var_name not in context:
                if self.strict_mode:
                    raise TemplateError(f"Undefined variable: {var_name}")
                return match.group(0)  # Return original if not strict

            value = context[var_name]

            if filter_name:
                value = self._apply_filter(value, filter_name, filter_arg)

            if value is None:
                return ""
            return str(value)

        return self.VARIABLE_PATTERN.sub(replace_var, template)

    def _process_conditionals(self, template: str, context: dict[str, Any]) -> str:
        """Process conditional sections in template."""

        def replace_conditional(match: re.Match) -> str:
            condition_var = match.group(1)
            true_content = match.group(2)
            false_content = match.group(3) or ""

            # Evaluate condition
            condition_value = context.get(condition_var, False)

            # Handle various truthy values
            if isinstance(condition_value, str):
                is_true = condition_value.lower() not in ("false", "0", "", "no", "none")
            elif isinstance(condition_value, (list, dict)):
                is_true = len(condition_value) > 0
            else:
                is_true = bool(condition_value)

            return true_content if is_true else false_content

        # Process conditionals recursively until no more matches
        prev_template = None
        while prev_template != template:
            prev_template = template
            template = self.CONDITIONAL_PATTERN.sub(replace_conditional, template)

        return template

    def _process_loops(self, template: str, context: dict[str, Any]) -> str:
        """Process loop sections in template."""

        def replace_loop(match: re.Match) -> str:
            item_name = match.group(1)
            list_name = match.group(2)
            loop_content = match.group(3)

            items = context.get(list_name, [])
            if not isinstance(items, (list, tuple)):
                if self.strict_mode:
                    raise TemplateError(f"Variable {list_name} is not iterable")
                return ""

            result = []
            for index, item in enumerate(items):
                # Create loop context
                loop_context = context.copy()
                loop_context[item_name] = item
                loop_context["loop"] = {
                    "index": index,
                    "index1": index + 1,
                    "first": index == 0,
                    "last": index == len(items) - 1,
                    "length": len(items),
                }

                # Process the loop content
                rendered = self._substitute_variables(loop_content, loop_context)
                rendered = self._process_conditionals(rendered, loop_context)
                result.append(rendered)

            return "".join(result)

        # Process loops recursively until no more matches
        prev_template = None
        while prev_template != template:
            prev_template = template
            template = self.LOOP_PATTERN.sub(replace_loop, template)

        return template

    def _remove_comments(self, template: str) -> str:
        """Remove template comments."""
        return self.COMMENT_PATTERN.sub("", template)

    def render(self, template: str, context: dict[str, Any]) -> str:
        """
        Render a template with the given context.

        Args:
            template: Template string with placeholders
            context: Dictionary of values to substitute

        Returns:
            Rendered template string
        """
        # Remove comments first
        result = self._remove_comments(template)

        # Process loops (they might contain variables and conditionals)
        result = self._process_loops(result, context)

        # Process conditionals
        result = self._process_conditionals(result, context)

        # Substitute remaining variables
        result = self._substitute_variables(result, context)

        return result

    def validate_template(self, template: str) -> tuple[bool, list[str]]:
        """
        Validate a template for syntax errors.

        Args:
            template: Template string to validate

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        # Check for unbalanced conditionals
        if_count = len(re.findall(r"\{%\s*if\s+\w+\s*%\}", template))
        endif_count = len(re.findall(r"\{%\s*endif\s*%\}", template))
        if if_count != endif_count:
            errors.append(f"Unbalanced if/endif: {if_count} if vs {endif_count} endif")

        # Check for unbalanced loops
        for_count = len(re.findall(r"\{%\s*for\s+\w+\s+in\s+\w+\s*%\}", template))
        endfor_count = len(re.findall(r"\{%\s*endfor\s*%\}", template))
        if for_count != endfor_count:
            errors.append(f"Unbalanced for/endfor: {for_count} for vs {endfor_count} endfor")

        # Check for malformed variables
        malformed = re.findall(r"\{\{[^}]*$|\$\{[^}]*$", template, re.MULTILINE)
        if malformed:
            errors.append(f"Malformed variable syntax: {malformed}")

        # Check for unbalanced brackets
        open_double = template.count("{{")
        close_double = template.count("}}")
        if open_double != close_double:
            errors.append(f"Unbalanced braces: {open_double} {{ vs {close_double} }}")

        return len(errors) == 0, errors

    def extract_variables(self, template: str) -> list[str]:
        """
        Extract all variable names from a template.

        Args:
            template: Template string

        Returns:
            List of variable names
        """
        variables = set()

        # Find all variable references
        for match in self.VARIABLE_PATTERN.finditer(template):
            variables.add(match.group(1))

        # Find conditional variables
        for match in re.finditer(r"\{%\s*if\s+(\w+)\s*%\}", template):
            variables.add(match.group(1))

        # Find loop iterables
        for match in re.finditer(r"\{%\s*for\s+\w+\s+in\s+(\w+)\s*%\}", template):
            variables.add(match.group(1))

        return sorted(list(variables))


class ChineseTextProcessor:
    """
    Processor for Chinese text in tickets.

    Handles proper formatting, character counting, and text alignment
    for Chinese content in power system documentation.
    """

    @staticmethod
    def count_display_width(text: str) -> int:
        """
        Count display width of text (Chinese chars count as 2).

        Args:
            text: Input text

        Returns:
            Display width
        """
        width = 0
        for char in text:
            if "\u4e00" <= char <= "\u9fff":  # CJK Unified Ideographs
                width += 2
            elif "\u3000" <= char <= "\u303f":  # CJK Punctuation
                width += 2
            elif "\uff00" <= char <= "\uffef":  # Fullwidth Forms
                width += 2
            else:
                width += 1
        return width

    @staticmethod
    def pad_to_width(text: str, width: int, align: str = "left") -> str:
        """
        Pad text to specified display width.

        Args:
            text: Input text
            width: Target display width
            align: Alignment ('left', 'right', 'center')

        Returns:
            Padded text
        """
        current_width = ChineseTextProcessor.count_display_width(text)
        padding_needed = max(0, width - current_width)

        if align == "left":
            return text + " " * padding_needed
        elif align == "right":
            return " " * padding_needed + text
        else:  # center
            left_padding = padding_needed // 2
            right_padding = padding_needed - left_padding
            return " " * left_padding + text + " " * right_padding

    @staticmethod
    def wrap_text(text: str, max_width: int) -> list[str]:
        """
        Wrap text to fit within max display width.

        Args:
            text: Input text
            max_width: Maximum display width per line

        Returns:
            List of wrapped lines
        """
        lines = []
        current_line = ""
        current_width = 0

        for char in text:
            char_width = 2 if "\u4e00" <= char <= "\u9fff" else 1

            if current_width + char_width > max_width:
                lines.append(current_line)
                current_line = char
                current_width = char_width
            else:
                current_line += char
                current_width += char_width

        if current_line:
            lines.append(current_line)

        return lines

    @staticmethod
    def format_number_chinese(number: int) -> str:
        """
        Format number in Chinese style (一, 二, 三...).

        Args:
            number: Integer to format

        Returns:
            Chinese number string
        """
        chinese_digits = ["零", "一", "二", "三", "四", "五", "六", "七", "八", "九"]
        chinese_units = ["", "十", "百", "千", "万"]

        if number == 0:
            return chinese_digits[0]

        if number < 0:
            return "负" + ChineseTextProcessor.format_number_chinese(-number)

        if number < 10:
            return chinese_digits[number]

        if number < 100:
            tens = number // 10
            ones = number % 10
            result = ""
            if tens > 1:
                result += chinese_digits[tens]
            result += "十"
            if ones > 0:
                result += chinese_digits[ones]
            return result

        # Handle larger numbers recursively
        result = ""
        str_num = str(number)
        for i, digit in enumerate(str_num):
            d = int(digit)
            unit_index = len(str_num) - i - 1
            if d != 0:
                result += chinese_digits[d]
                if unit_index < len(chinese_units):
                    result += chinese_units[unit_index]
            elif result and not result.endswith("零"):
                result += "零"

        return result.rstrip("零")

    @staticmethod
    def format_ordinal_chinese(number: int) -> str:
        """
        Format ordinal number in Chinese (第一, 第二...).

        Args:
            number: Integer to format

        Returns:
            Chinese ordinal string
        """
        return "第" + ChineseTextProcessor.format_number_chinese(number)
