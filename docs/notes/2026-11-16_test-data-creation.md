give the public kaggle dataset https://www.kaggle.com/datasets/langzhelu/cs682-bfcl-v4-test-candidates

and the macini hosted gemma4 e2b 4bit url: http://127.0.0.1:8888/v1

write a script that will first run the v4 benchmark on the model, to get results, 

then with setted criteria select the test dataset base on the running results. 

the result running should show progress, and estimate finish time

use the model properly each task should use a new context window, and manage the cache properly to prevent oom through long hroizon task. 

after get the results, write a new html to visualize the test data components, for each category pick one example with input, agent output, and evaluation process. and how we can build training trajectories around it 