from tests.test_environment import isolated_test_environment
from tests.test_workflow import test_session_memory
import tests.test_workflow as workflow_tests


if __name__ == "__main__":
    with isolated_test_environment() as graph:
        workflow_tests.orchestrator = graph
        test_session_memory()
