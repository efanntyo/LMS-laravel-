import contextlib
import io
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch
import demo_service


class WalkthroughFailureTests(unittest.TestCase):
    def verify_failure_cleanup(self, failure_path):
        real_request, real_popen = demo_service.request, subprocess.Popen
        owned = []
        directories = []

        def start(*args, **kwargs):
            process = real_popen(*args, **kwargs)
            owned.append(process)
            directories.append(Path(kwargs['cwd']))
            return process

        def wrong_payload(base, path, *args, **kwargs):
            payload, headers = real_request(base, path, *args, **kwargs)
            if path == failure_path:
                return {'unexpected': 'synthetic contract failure'}, headers
            return payload, headers

        stdout = io.StringIO()
        with patch('demo_service.subprocess.Popen', side_effect=start), \
                patch('demo_service.request', side_effect=wrong_payload), \
                contextlib.redirect_stdout(stdout):
            with self.assertRaises(AssertionError):
                demo_service.main()
        self.assertEqual(stdout.getvalue(), '')
        self.assertEqual(len(owned), 1)
        self.assertIsNotNone(owned[0].poll())
        self.assertFalse(directories[0].exists())

    def test_health_mismatch_has_no_false_success_and_cleans_owned_process(self):
        self.verify_failure_cleanup('/health')

    def test_late_rejection_mismatch_has_no_false_success_and_cleans_owned_process(self):
        self.verify_failure_cleanup('/search?query=x&limit=0')


if __name__ == '__main__':
    unittest.main()
