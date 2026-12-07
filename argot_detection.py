"""Argot detection is planned. This module currently exposes clear stubs.

A future implementation should use a configurable slang vocabulary, context
features, and an explicit confidence score rather than returning unvalidated
matches.
"""


def data_collection(filepath):
    return []


def is_argot(word):
    raise NotImplementedError("Argot detection is not implemented yet")


def detection_process(word):
    raise NotImplementedError("Argot detection is not implemented yet")


def text_processing(filepath):
    with open(filepath, "r", encoding="utf-8") as poem:
        return poem.read().split()
