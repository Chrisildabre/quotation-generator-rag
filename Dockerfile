FROM public.ecr.aws/lambda/python:3.11

RUN yum install -y gcc gcc-c++ && yum clean all

COPY requirements.txt ${LAMBDA_TASK_ROOT}/

# Install CPU-only torch FIRST, from PyTorch's own CPU index — avoids
# pip pulling the default GPU/CUDA build, which bundles several GB of
# unnecessary NVIDIA libraries we'll never use in Lambda.
RUN pip install --no-cache-dir torch==2.2.2 --index-url https://download.pytorch.org/whl/cpu

RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

RUN pip install --no-cache-dir mangum

COPY src/ ${LAMBDA_TASK_ROOT}/src/
COPY data/ ${LAMBDA_TASK_ROOT}/data/

ENV HF_HOME=/tmp/huggingface
ENV TRANSFORMERS_CACHE=/tmp/huggingface
ENV OMP_NUM_THREADS=1
ENV TOKENIZERS_PARALLELISM=false
ENV KMP_DUPLICATE_LIB_OK=TRUE

CMD ["src.lambda_handler.handler"]