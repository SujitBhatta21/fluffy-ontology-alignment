"""
REFACTORED BASED ON SYSTEM REQUIREMENTS.
Sourced from: https://docs.python.org/3/library/concurrent.futures.html#threadpoolexecutor-example 
"""
import datetime
import concurrent.futures
from matchers.lexicalMatcher import lexicalMatcherScaled


"""
Sourced from: https://www.geeksforgeeks.org/python/python-program-to-convert-seconds-into-hours-minutes-and-seconds/ 
Function to convert seconds into string hh:mm:ss time format.
(Might or might not use it seconds is fine at the moment)
"""
def convertTimeFormat(seconds):
    return str(datetime.timedelta(seconds=seconds))


"""
Function to give exception error for any matcher process exceeding 2 hours.
"""
def runWithTimeOut(func, *args, **kwargs):   
    TIMEOUT_SECONDS = 7200 # 2hrs (tested function works; interrupted on 0.1 sec)

    executor = concurrent.futures.ThreadPoolExecutor()
    future = executor.submit(func, *args, **kwargs) # Passing 10s task
    try:
        # result() will wait for TIMEOUT_SECONDS and then raise TimeoutError
        result = future.result(timeout=TIMEOUT_SECONDS)
        print(result)
        return result
    except concurrent.futures.TimeoutError:
        future.cancel()
        executor.shutdown(wait=False)
        raise Exception(f"EXCEPTION TIMEOUT: {func.__name__} interrupted: exceeded {TIMEOUT_SECONDS} seconds.")