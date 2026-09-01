from ai_core.models import GenerationJob


class GenerationPlanner:

    def build(self, state):

        jobs = []

        for order, file in enumerate(state.file_map):

            jobs.append(

                GenerationJob(
                    order=order,
                    path=file.path,
                    generator=file.generator,
                    dependencies=[],
                )

            )

        jobs.sort(key=lambda x: x.order)

        return jobs