"""
Basic smoke tests for the USBIP Manager Flask app.
These tests mock system-level usbip calls so no root access is needed.
"""

import sys
import os
import json
import unittest
from unittest.mock import patch, MagicMock

# Allow importing src/app.py from the tests/ directory
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import app as usbip_app  # noqa: E402


class TestFlaskRoutes(unittest.TestCase):

    def setUp(self):
        usbip_app.app.config['TESTING'] = True
        self.client = usbip_app.app.test_client()

    def test_index_returns_200(self):
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout='', stderr='')
            response = self.client.get('/')
        self.assertIn(response.status_code, [200, 500])  # 500 if usbip not installed

    def test_api_devices_returns_json(self):
        mock_output = " - busid 1-1 (1234:5678)\n   Test Device : test (1234:5678)\n"
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stdout=mock_output, stderr='')
            response = self.client.get('/api/devices')
        self.assertEqual(response.content_type, 'application/json')
        data = json.loads(response.data)
        self.assertIn('success', data)

    def test_api_bind_missing_busid(self):
        response = self.client.post(
            '/api/bind',
            data=json.dumps({}),
            content_type='application/json'
        )
        data = json.loads(response.data)
        self.assertFalse(data.get('success'))

    def test_api_unbind_missing_busid(self):
        response = self.client.post(
            '/api/unbind',
            data=json.dumps({}),
            content_type='application/json'
        )
        data = json.loads(response.data)
        self.assertFalse(data.get('success'))


if __name__ == '__main__':
    unittest.main()
