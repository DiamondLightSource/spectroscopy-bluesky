from pydantic import BaseModel


class ShapeParameters(BaseModel):
    vals_per_row: int

    fill_direction: int = 1
    """fill direction of first row (1 for +ve, -1 for negative) """

    snake_fill: bool = False

    def get_fill_direction(self, row_index):
        if not self.snake_fill:
            return self.fill_direction

        return self.fill_direction if row_index % 2 == 0 else -1 * self.fill_direction


class ProcessorOutput(BaseModel):
    output_path: str
    function_name: str
    data_names: list[str]
    shape_parameters: ShapeParameters | None = None


class ProcessorSetup(BaseModel):
    input_files: list[str]
    output_file: str
    no_new_data_timeout: float = 5.0
    source_timeout: float = 30.0
    process_loop_sleep_secs: float = 1.0
    processor_outputs: list[ProcessorOutput]
