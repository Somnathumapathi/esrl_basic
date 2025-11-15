class VideoScriptGenerator:
    def __init__(self, llm):
        self.llm = llm

    def create_script(self, full_text):
        return self.llm.generate_script(full_text)
