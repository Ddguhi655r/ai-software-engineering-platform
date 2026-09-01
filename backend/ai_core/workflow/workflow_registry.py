class WorkflowRegistry:

    _workflows = {}

    @classmethod
    def register(cls, workflow):

        cls._workflows[workflow.name] = workflow

    @classmethod
    def get(cls, name):

        return cls._workflows[name]

    @classmethod
    def exists(cls, name):

        return name in cls._workflows