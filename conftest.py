"""Tests replace parts of our modules (a fake payment company, for one). The app must keep
those modules, so the code is marked as already loaded before any test runs."""
import sys

import fresh_code

setattr(sys, fresh_code.STAMP, fresh_code.stamp())
