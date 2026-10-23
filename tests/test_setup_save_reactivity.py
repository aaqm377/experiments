"""Run the notebook's actual save cells in Marimo with disk writes mocked."""
import ast
import copy
from pathlib import Path
import queue
import unittest

from marimo._ast.app_config import _AppConfig
from marimo._config.config import DEFAULT_CONFIG
from marimo._messaging.types import KernelStreams, NoopStream
from marimo._runtime.commands import AppMetadata, ExecuteCellCommand, UpdateUIElementCommand
from marimo._runtime.kernel_lifecycle import KernelArgs, kernel_session
from marimo._session.model import SessionMode

NOTEBOOK = Path(__file__).resolve().parents[1] / 'main_hub.py'


def cell_body(definition):
    tree = ast.parse(NOTEBOOK.read_text())
    cell = next(f for f in tree.body if isinstance(f, ast.FunctionDef) and any(
        isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and n.id == definition for n in ast.walk(f)))
    return '\n'.join(ast.unparse(n) for n in cell.body if not isinstance(n, ast.Return))


class SetupSaveReactivityTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        args = KernelArgs(streams=KernelStreams(stream=NoopStream(), stdout=None, stderr=None, stdin=None),
            debugger=None, configs={}, app_metadata=AppMetadata(query_params={}, cli_args={}, app_config=_AppConfig()),
            user_config=copy.deepcopy(DEFAULT_CONFIG), mode=SessionMode.RUN,
            control_queue=queue.Queue(), set_ui_element_queue=queue.Queue(), virtual_file_storage=None)
        self.session = kernel_session(args)
        self.kernel, _ = self.session.__enter__()
        self.addCleanup(self.session.__exit__, None, None, None)
        initial = '''import marimo as mo
from types import SimpleNamespace
from pathlib import Path
from functions.main_hub.views import setup_review as setup_review_view
get_run_catalog_revision,set_run_catalog_revision=mo.state(0)
get_selected_run_name,set_selected_run_name=mo.state(None)
get_experiment_tab,set_experiment_tab=mo.state("Set up a new run")
save_calls=[]
validation_calls=[]
validation_error=[]
def save_integrated_setup(*args,**kwargs):
    save_calls.append(len(save_calls)+1)
    if len(save_calls)>4:
        raise RuntimeError("Safety stop: duplicate saves")
    return SimpleNamespace(run_path=Path("/tmp/verification-only/261016_redmap_test_r5"))
def prepare_save(**kwargs):
    validation_calls.append(1)
    if validation_error:
        raise ValueError("Preview is stale")
    return SimpleNamespace(master_config_text="",overwrite_existing=True)
setup_session=SimpleNamespace(prepare_setup_save=prepare_save)
integrated_setup_draft=SimpleNamespace(mode="edit",experiment_name="261016_redmap_test_r5")
integrated_save_confirm=SimpleNamespace(value=True)
integrated_overwrite_name=SimpleNamespace(value="261016_redmap_test_r5")
integrated_workbook_preview=object()
integrated_edit_config_draft=object()
integrated_edit_config_editor=SimpleNamespace(value="")
config_preview_editor=SimpleNamespace(value="")
experimental_condition_plan_editor=SimpleNamespace(value=[])
'''
        tree = ast.parse(NOTEBOOK.read_text())
        handoff = next(f for f in tree.body if isinstance(f, ast.FunctionDef)
            and any(a.arg == 'integrated_save_result' for a in f.args.args)
            and any(isinstance(n, ast.Name) and n.id == 'set_experiment_tab' for n in ast.walk(f)))
        codes = [('init', initial), ('button', cell_body('integrated_save_button')),
            ('state', cell_body('get_setup_save_state')),
            # Condense the audited catalog -> selected run -> config draft path.
            ('catalog', 'config_draft=get_run_catalog_revision()'),
            ('save', cell_body('integrated_save_result')),
            ('handoff', '\n'.join(ast.unparse(n) for n in handoff.body if not isinstance(n, ast.Return)))]
        await self.kernel.run([ExecuteCellCommand(cell_id=cid, code=code) for cid, code in codes])
        self.assertFalse(self.kernel.errors)
        self.button = self.kernel.globals['integrated_save_button']

    async def click(self, count):
        await self.kernel.set_ui_element_value(UpdateUIElementCommand(object_ids=[self.button._id], values=[count]), notify_frontend=False)

    async def refresh(self):
        await self.kernel.run([ExecuteCellCommand(cell_id='catalog', code='config_draft=get_run_catalog_revision()')])

    async def test_one_click_saves_once_and_refreshes_do_not_replay_it(self):
        g=self.kernel.globals
        self.assertEqual(g['save_calls'], [])
        await self.click(1)
        self.assertEqual(g['save_calls'], [1])
        self.assertEqual(g['get_run_catalog_revision'](), 1)
        self.assertEqual(g['get_experiment_tab'](), 'Process a run')
        for _ in range(3):
            await self.refresh()
        self.assertEqual(g['save_calls'], [1])
        self.assertEqual(g['get_run_catalog_revision'](), 1)
        self.assertIsNotNone(g['integrated_save_result'])
        # A later intentional click remains usable.
        await self.click(2)
        self.assertEqual(g['save_calls'], [1,2])
        self.assertEqual(g['get_run_catalog_revision'](), 2)
        self.assertIs(self.button, g['integrated_save_button'])

    async def test_failed_validation_is_consumed_and_next_click_can_retry(self):
        g=self.kernel.globals
        g['validation_error'].append(True)
        await self.click(1)
        self.assertEqual(g['validation_calls'], [1])
        self.assertEqual(g['save_calls'], [])
        self.assertEqual(g['integrated_save_error'], 'Preview is stale')
        await self.refresh()
        self.assertEqual(g['validation_calls'], [1])
        self.assertEqual(g['integrated_save_error'], 'Preview is stale')
        g['validation_error'].clear()
        await self.click(2)
        self.assertEqual(g['save_calls'], [1])
        self.assertIsNone(g['integrated_save_error'])


if __name__=='__main__': unittest.main()
