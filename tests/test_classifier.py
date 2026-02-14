from __future__ import annotations

from classifiers.classifier import classify


def test_classifier_web():
    assert classify("Try SQLi on this endpoint") == "web"


def test_classifier_crypto():
    assert classify("RSA modulo prime") == "crypto"


def test_classifier_forensics_by_ext():
    assert classify("", ["capture.pcap"]) == "forensics"


def test_classifier_default_misc():
    assert classify("hello") == "misc"
