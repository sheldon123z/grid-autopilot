"""
自定义 State Reducers

为 LangGraph 状态提供自定义的 reducer 函数，用于控制状态更新行为。
"""

from operator import add
from typing import Any, Callable, Optional, TypeVar

T = TypeVar("T")


def add_to_list(left: list[T], right: list[T] | T) -> list[T]:
    """
    列表追加 reducer

    将新元素追加到列表末尾。支持追加单个元素或列表。

    Args:
        left: 原始列表
        right: 要追加的元素或列表

    Returns:
        合并后的列表

    Example:
        >>> add_to_list([1, 2], [3, 4])
        [1, 2, 3, 4]
        >>> add_to_list([1, 2], 3)
        [1, 2, 3]
    """
    if left is None:
        left = []
    if isinstance(right, list):
        return left + right
    return left + [right]


def add_errors(left: list[str], right: list[str] | str) -> list[str]:
    """
    错误列表追加 reducer

    专门用于追加错误信息的 reducer。

    Args:
        left: 原始错误列表
        right: 要追加的错误或错误列表

    Returns:
        合并后的错误列表
    """
    if left is None:
        left = []
    if isinstance(right, str):
        return left + [right]
    return left + right


def replace_value(left: T, right: T) -> T:
    """
    值替换 reducer

    直接用新值替换旧值。

    Args:
        left: 原始值
        right: 新值

    Returns:
        新值
    """
    return right


def merge_dict(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    """
    字典合并 reducer

    浅合并两个字典。

    Args:
        left: 原始字典
        right: 要合并的字典

    Returns:
        合并后的字典
    """
    if left is None:
        left = {}
    if right is None:
        return left
    return {**left, **right}


def deep_merge_dict(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    """
    字典深度合并 reducer

    递归合并嵌套字典。

    Args:
        left: 原始字典
        right: 要合并的字典

    Returns:
        深度合并后的字典
    """
    if left is None:
        left = {}
    if right is None:
        return left

    result = dict(left)
    for key, value in right.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_dict(result[key], value)
        else:
            result[key] = value
    return result


def increment_counter(left: int, right: int) -> int:
    """
    计数器递增 reducer

    Args:
        left: 原始值
        right: 增量

    Returns:
        递增后的值
    """
    if left is None:
        left = 0
    return left + right


def keep_latest(left: T, right: Optional[T]) -> T:
    """
    保留最新非空值 reducer

    如果新值为 None，则保留旧值。

    Args:
        left: 原始值
        right: 新值

    Returns:
        非空的最新值
    """
    if right is None:
        return left
    return right


def create_list_reducer(
    max_size: Optional[int] = None,
    dedup: bool = False,
) -> Callable[[list[T], list[T] | T], list[T]]:
    """
    创建自定义列表 reducer

    Args:
        max_size: 最大列表长度，超过时保留最新的
        dedup: 是否去重

    Returns:
        自定义的列表 reducer 函数
    """

    def reducer(left: list[T], right: list[T] | T) -> list[T]:
        if left is None:
            left = []
        if isinstance(right, list):
            result = left + right
        else:
            result = left + [right]

        if dedup:
            seen = set()
            unique = []
            for item in result:
                # 尝试将 item 转换为可哈希类型
                try:
                    key = hash(item)
                except TypeError:
                    key = id(item)
                if key not in seen:
                    seen.add(key)
                    unique.append(item)
            result = unique

        if max_size is not None and len(result) > max_size:
            result = result[-max_size:]

        return result

    return reducer
