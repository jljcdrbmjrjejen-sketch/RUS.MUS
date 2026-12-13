# -*- coding: utf-8 -*-
"""Единый формат ответов API."""
from .presenters import build_meta


def ok(data, count=None, **extra):
    return {"data": data, "meta": build_meta(count, **extra)}
