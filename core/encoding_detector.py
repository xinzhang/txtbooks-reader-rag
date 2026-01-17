"""Chinese text encoding detection."""

import chardet
from pathlib import Path
from utils.logger import setup_logger

logger = setup_logger(__name__)


class EncodingDetector:
    """Detects Chinese text file encodings."""

    FALLBACK_ENCODINGS = ["utf-8", "gbk", "gb18030", "big5", "gb2312"]
    CHUNK_SIZE = 10240  # Read 10KB for detection

    def detect(self, file_path: Path) -> str:
        """Detect file encoding using multi-stage detection.

        Args:
            file_path: Path to the file

        Returns:
            Detected encoding name

        Raises:
            IOError: If file cannot be read
            ValueError: If encoding cannot be detected
        """
        try:
            # Stage 1: Try chardet
            encoding = self._chardet_detect(file_path)
            if encoding and self._validate_encoding(file_path, encoding):
                logger.debug(f"Detected encoding: {encoding} for {file_path.name}")
                return encoding

            # Stage 2: Try fallback encodings
            for enc in self.FALLBACK_ENCODINGS:
                if self._validate_encoding(file_path, enc):
                    logger.debug(f"Using fallback encoding: {enc} for {file_path.name}")
                    return enc

            # If all else fails, use UTF-8 (most common)
            logger.warning(f"Could not detect encoding for {file_path.name}, using UTF-8")
            return "utf-8"

        except Exception as e:
            logger.error(f"Error detecting encoding for {file_path}: {e}")
            raise IOError(f"Failed to detect encoding: {e}")

    def _chardet_detect(self, file_path: Path) -> str:
        """Detect encoding using chardet library.

        Args:
            file_path: Path to the file

        Returns:
            Detected encoding or None
        """
        try:
            with open(file_path, "rb") as f:
                raw_data = f.read(self.CHUNK_SIZE)

            result = chardet.detect(raw_data)

            # Use result if confidence is above threshold
            if result["encoding"] and result["confidence"] > 0.7:
                # Normalize encoding names
                encoding = result["encoding"].lower()
                if "utf" in encoding and "8" in encoding:
                    return "utf-8"
                elif "gb" in encoding:
                    if "18030" in encoding:
                        return "gb18030"
                    elif "2312" in encoding:
                        return "gb2312"
                    else:
                        return "gbk"
                elif "big5" in encoding:
                    return "big5"

            return None

        except Exception as e:
            logger.debug(f"chardet detection failed: {e}")
            return None

    def _validate_encoding(self, file_path: Path, encoding: str) -> bool:
        """Validate if a file can be read with the given encoding.

        Args:
            file_path: Path to the file
            encoding: Encoding to test

        Returns:
            True if encoding is valid
        """
        try:
            with open(file_path, "r", encoding=encoding) as f:
                # Try to read first line
                f.readline()
            return True
        except (UnicodeDecodeError, UnicodeError):
            return False
        except Exception:
            return False
