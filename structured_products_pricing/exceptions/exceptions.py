class MissingSimulationConfigParameter(Exception):
    """Exception raised when a required simulation parameter is missing."""

    def __init__(self, parameter_name: str):
        self.parameter_name = parameter_name
        self.message = f"Missing required simulation parameter: {self.parameter_name}"
        super().__init__(self.message)


class ModelInitializationError(Exception):
    """Exception raised for errors in the initialization of a market model."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)
