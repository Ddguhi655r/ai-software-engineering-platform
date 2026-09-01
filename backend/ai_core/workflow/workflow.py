class Workflow:
    """
    A collection of workflow steps executed in order.
    """

    def __init__(self, name: str):
        self.name = name
        self.steps = []

    def add_step(self, step):
        self.steps.append(step)

    def execute(self, state):

        for step in self.steps:
            state = step.execute(state)

        return state