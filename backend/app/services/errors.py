class VoiceError(Exception):
    """Lỗi của pipeline giọng nói (TTS / voice cloning) kèm mã HTTP phù hợp."""

    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
