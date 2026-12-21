"""Offline activation tests, without changing real adapter choices."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import model_activation as registry
import ask_novatech as app


class ActivationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher = patch.object(registry, 'ADAPTERS', Path(tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.key = 'qwen-dashboard-0123456789ab'
        self.path = registry.ADAPTERS/self.key
        self.path.mkdir()
        (self.path/'settings.json').write_text(json.dumps(dict(model='qwen',steps=2)))
        (self.path/'adapter_config.json').write_text(json.dumps(dict(model='qwen',iters=2,fine_tune_type='lora')))
        (self.path/'adapters.safetensors').write_bytes(b'invalid')
        (self.path/'train.log').write_text('train 50% 1/2')

    def test_only_completed(self):
        self.assertEqual(len(registry.inventory()['qwen']['options']),1)
        (self.path/'completed').touch()
        self.assertEqual(registry.inventory()['qwen']['options'][1]['id'],self.key)

    def test_reject_invalid_choice(self):
        for key in ('../other',self.key.replace('qwen','smol'),self.key):
            with self.assertRaises(ValueError):
                registry.activate(dict(model='qwen',id=key))
        self.assertEqual(registry.active('qwen'),('default',''))

    def test_failed_load_preserves_selection(self):
        (self.path/'completed').touch()
        with patch.object(app,'load_version',side_effect=ValueError):
            with self.assertRaises(ValueError):
                registry.activate(dict(model='qwen',id=self.key))
        self.assertEqual(registry.active('qwen'),('default',''))

    def test_shared_selection_and_original_model(self):
        with patch.object(app,'load_version',return_value=(None,None)) as load:
            (registry.ADAPTERS/'qwen-active.json').write_text(json.dumps(dict(id=self.key,digest='test')))
            app.load_tuned('qwen')
            load.assert_called_with('qwen',True,self.key,'test')
            app.load_tuned('qwen',False)
            load.assert_called_with('qwen',False,'default','')
            registry.activate(dict(model='qwen',id='default'))
            self.assertEqual(registry.active('qwen'),('default',''))
