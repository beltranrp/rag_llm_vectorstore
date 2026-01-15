# RAG Vector Store Upload

## Description
This project provides a Streamlit-based admin interface for building and managing a RAG (Retrieval-Augmented Generation) vector store. The `upload.py` script enables you to:
- Upload PDF documents through an intuitive web interface.
- Automatically split documents into optimally-sized chunks for semantic processing.
- Generate high-quality embeddings using AWS Bedrock's Titan embedding model.
- Build a FAISS vector store for fast and efficient similarity search.
- Persist the vector store by uploading FAISS index files to AWS S3 for long-term storage and retrieval.

## Application Screenshot

Here's what the application looks like when running successfully:

![Upload Page](images/upload_page.png)

## Technologies Used
- **Streamlit**: Interactive web interface for document upload and management.
- **AWS Bedrock**: Generates embeddings using Amazon Titan Text Embeddings v2 model.
- **FAISS**: Facebook AI Similarity Search library for efficient vector storage and retrieval.
- **boto3**: AWS SDK for Python, used for S3 and Bedrock service integration.
- **LangChain**: Framework for document loading, text splitting, and embedding workflows.
- **PyPDF**: PDF document parsing and text extraction.
- **sentence-transformers**: Fallback embedding model for local development.

## Instructions to Run Locally

1. **Clone the Repository**
   ```bash
   git clone <your-repository-url>
   cd rag_vectorstore_upload
   ```

2. **Set Up Environment Variables**
   - Create a `.env` file in the project root with the following content:
     ```env
     CHU_LLM_PDS=<your-s3-bucket-name>
     ```
   - Replace `<your-s3-bucket-name>` with the name of your S3 bucket where vector stores will be stored.

3. **Install Dependencies**
   - Ensure you have Python installed (>= 3.8).
   - Install the required Python packages:
     ```bash
     pip install -r requirements.txt
     ```

4. **Configure AWS Credentials**
   - Ensure your AWS credentials are properly configured with access to:
     - S3 (for vector store storage)
     - Bedrock (for embedding generation)
   - You can configure credentials using AWS CLI or environment variables.

5. **Run the Application**
   - Start the Streamlit app:
     ```bash
     streamlit run upload.py
     ```

6. **Upload and Process Documents**
   - Open the web interface (typically at `http://localhost:8501`).
   - Upload a PDF file through the interface.
   - Optionally provide a product name or identifier.
   - The script will process the file, generate embeddings, and upload the FAISS index to S3.

## Running with Docker

If you prefer to run the application using Docker:

1. **Build the Docker Image**
   ```bash
   docker build -t rag-vectorstore-upload .
   ```

2. **Run the Docker Container**
   ```bash
   docker run -p 8083:8083 \
     -e CHU_LLM_PDS=<your-s3-bucket-name> \
     -e AWS_ACCESS_KEY_ID=<your-aws-access-key> \
     -e AWS_SECRET_ACCESS_KEY=<your-aws-secret-key> \
     -e AWS_DEFAULT_REGION=<your-aws-region> \
     rag-vectorstore-upload
   ```
   
   - Replace `<your-s3-bucket-name>` with your S3 bucket name.
   - Replace `<your-aws-access-key>` and `<your-aws-secret-key>` with your AWS credentials.
   - Replace `<your-aws-region>` with your AWS region (e.g., `us-east-1`).

3. **Access the Application**
   - Open your browser and navigate to `http://localhost:8083`.

**Alternative: Using .env file with Docker**

If you prefer to use a `.env` file, you can run:
```bash
docker run -p 8083:8083 --env-file .env rag-vectorstore-upload
```

Make sure your `.env` file includes all necessary environment variables:
```env
CHU_LLM_PDS=<your-s3-bucket-name>
AWS_ACCESS_KEY_ID=<your-aws-access-key>
AWS_SECRET_ACCESS_KEY=<your-aws-secret-key>
AWS_DEFAULT_REGION=<your-aws-region>
```

## Notes for Developers
- **AWS Credentials**: Ensure AWS credentials are configured locally with appropriate permissions for S3 bucket access and Bedrock service usage.
- **Temporary Storage**: FAISS index files are temporarily saved in the `/tmp` directory before being uploaded to S3.
- **Embedding Model**: The application uses AWS Bedrock's `amazon.titan-embed-text-v2:0` model for generating embeddings.
- **Fallback Support**: If Bedrock embeddings fail, the script can fall back to using a local `sentence-transformers` model.
- **LangChain Compatibility**: The code supports both `langchain_aws` (preferred) and `langchain_community` packages for Bedrock embeddings.
- **Debugging**: Use `st.write()` or Streamlit's debugging features for troubleshooting during development.
- **Document Processing**: Uses `RecursiveCharacterTextSplitter` for intelligent text chunking that preserves semantic meaning.

## Troubleshooting
- **Missing Dependencies**: Ensure all required Python packages are installed using `pip install -r requirements.txt`.
- **AWS Access Issues**: 
  - Verify your AWS credentials are properly configured.
  - Confirm you have the necessary IAM permissions for S3 (read/write) and Bedrock (invoke model).
  - Check that the `CHU_LLM_PDS` environment variable is set correctly.
- **Environment Variables**: 
  - Double-check the `.env` file exists in the project root.
  - Ensure the S3 bucket name in `CHU_LLM_PDS` is correct and accessible.
- **Bedrock Model Access**: 
  - Verify that the `amazon.titan-embed-text-v2:0` model is enabled in your AWS Bedrock console.
  - Ensure your AWS region supports Bedrock services.
- **Import Errors**: 
  - If you encounter import errors for BedrockEmbeddings, install `langchain-aws` package.
  - For other dependency issues, check that all packages in `requirements.txt` are compatible.

For further assistance, refer to the AWS Bedrock and LangChain documentation.