import logging
import os
from datetime import datetime

def setup_app_logger(module_name):
    # Ensure logs directory exists
    if not os.path.exists('logs'):
        os.makedirs('logs')
        
    logger = logging.getLogger(module_name)
    logger.setLevel(logging.DEBUG)

    # File Handler for detailed tracing
    log_file = f"logs/system_trace_{datetime.now().strftime('%Y%m%d')}.log"
    fh = logging.FileHandler(log_file)
    fh.setLevel(logging.DEBUG)

    # Console Handler for real-time status
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)

    # Formatting
    formatter = logging.Formatter('%(asctime)s | %(name)s | %(levelname)s | %(message)s')
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)

    # Avoid duplicate handlers if script is re-run
    if not logger.handlers:
        logger.addHandler(fh)
        logger.addHandler(ch)
        
    return logger


