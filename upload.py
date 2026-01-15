import boto3
import streamlit as st
import os
import uuid
from dotenv import load_dotenv

# Load environment variables from Admin/.env if present (local dev convenience)
load_dotenv()

## s3_client
s3_client = boto3.client("s3")
# Use the same environment variable name as the User app. See notes in User/app.py
BUCKET_NAME = os.getenv("CHU_LLM_PDS")
if not BUCKET_NAME:
    raise EnvironmentError(
        "Environment variable CHU_LLM_PDS is not set. Please set it to your S3 bucket name before running the admin app.\n"
        "Example (zsh): export CHU_LLM_PDS=my-bucket-name"
    )

## Bedrock embeddings provider
# Prefer the supported langchain_aws package (new location). Fall back to
# community implementations if langchain_aws is not installed.
try:
    from langchain_aws import BedrockEmbeddings  # preferred for newer LangChain installs
except Exception:
    try:
        
        from langchain_community.embeddings import BedrockEmbeddings
    except Exception:
        # Keep the import error descriptive so users know what to install.
        raise ImportError(
            "BedrockEmbeddings not found. Install 'langchain_aws' or 'langchain_community' package. "
            "Example: pip install langchain-aws or pip install langchain-community"
        )

## Text Splitter
from langchain.text_splitter import RecursiveCharacterTextSplitter

## Pdf Loader
from langchain_community.document_loaders import PyPDFLoader

## import FAISS
from langchain_community.vectorstores import FAISS

bedrock_client = boto3.client(service_name="bedrock-runtime")
bedrock_embeddings = BedrockEmbeddings(model_id="amazon.titan-embed-text-v2:0", client=bedrock_client)

def get_unique_id():
    # Use hex form (no dashes) and guard against unexpected empty values.
    uid = uuid.uuid4()
    uid_str = uid.hex if hasattr(uid, "hex") else str(uid)
    if not uid_str:
        # This should never happen; raise an explicit error so it's easy to debug.
        raise RuntimeError("Generated UUID is empty")
    return uid_str


## Split the pages / text into chunks
def split_text(pages, chunk_size, chunk_overlap):
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    docs = text_splitter.split_documents(pages)
    return docs

## create vector store
def create_vector_store(request_id, documents):
    # Try Bedrock embeddings first. If Bedrock returns an error (for example
    # an invalid model identifier), fall back to a local sentence-transformers
    # embedding model so Admin can continue to create the FAISS index locally.
    try:
        vectorstore_faiss = FAISS.from_documents(documents, bedrock_embeddings)
    except ValueError as e:
        # This commonly happens when the model_id provided to Bedrock is invalid
        # or the account doesn't have access to the model. Try a local fallback.
        st.warning(f"Bedrock embeddings failed: {e}. Attempting local sentence-transformers fallback.")
        try:
            from sentence_transformers import SentenceTransformer
        except Exception as exc:
            # Re-raise with helpful guidance
            raise RuntimeError(
                "Bedrock embeddings failed and sentence-transformers is not installed in this environment. "
                "Install sentence-transformers (`pip install sentence-transformers`) or fix the Bedrock model_id/permissions."
            ) from exc

        class HFEmbeddingWrapper:
            """Simple wrapper implementing embed_documents/embed_query expected by FAISS.from_documents."""
            def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
                self._model = SentenceTransformer(model_name)

            def embed_documents(self, texts):
                # texts is a list of strings
                embs = self._model.encode(texts, convert_to_numpy=True)
                # convert numpy arrays to python lists for compatibility
                return [e.tolist() for e in embs]

            def embed_query(self, text):
                emb = self._model.encode([text], convert_to_numpy=True)[0]
                return emb.tolist()

        hf_wrapper = HFEmbeddingWrapper()
        vectorstore_faiss = FAISS.from_documents(documents, hf_wrapper)
    file_name=f"{request_id}.bin"
    folder_path="/tmp/"
    vectorstore_faiss.save_local(index_name=file_name, folder_path=folder_path)

    ## upload to S3
    s3_client.upload_file(Filename=folder_path + "/" + file_name + ".faiss", Bucket=BUCKET_NAME, Key="my_faiss.faiss")
    s3_client.upload_file(Filename=folder_path + "/" + file_name + ".pkl", Bucket=BUCKET_NAME, Key="my_faiss.pkl")

    return True

## main method
def main():
    # Streamlit UI for uploading documents
    st.title("Admin: Upload Documents")

    # File uploader
    uploaded_file = st.file_uploader("Choose a PDF file", type="pdf")

    # Optional product name input
    product_name = st.text_input("Enter product name (optional)")

    # Upload button
    if st.button("Upload"):
        if uploaded_file is not None:
            try:
                # Save the uploaded file temporarily
                temp_file_path = f"/tmp/{uploaded_file.name}"
                with open(temp_file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())

            except Exception as e:
                st.error(f"An error occurred: {e}")
        else:
            st.warning("Please upload a PDF file.")

    if uploaded_file is not None and product_name:
        request_id = get_unique_id()
        # Debug output to help track down cases where the id appears null in the UI.
        #st.write(f"Request Id: {request_id}")
        #st.write("DEBUG request_id repr:", repr(request_id))
        ##st.write("DEBUG request_id type:", type(request_id).__name__)
        saved_file_name = f"{request_id}.pdf"
        with open(saved_file_name, mode="wb") as w:
            w.write(uploaded_file.getvalue())

        loader = PyPDFLoader(saved_file_name)
        pages = loader.load_and_split()

       # st.write(f"Total Pages: {len(pages)}")

        ## Split Text
        splitted_docs = split_text(pages, 1000, 200)
        #st.write(f"Splitted Docs length: {len(splitted_docs)}")
        #st.write("===================")
       # st.write(splitted_docs[0])
        #st.write("===================")
        #st.write(splitted_docs[1])

        # Add product name to metadata
        for doc in splitted_docs:
            doc.metadata["product_name"] = product_name

        #st.write("Creating the Vector Store")
        result = create_vector_store(request_id, splitted_docs)

        if result:
            st.success("PDF processed successfully")  # Highlighted in green
        else:
            st.error("Error!! Please check logs.")
    else:
        st.warning("Please upload a file and enter a product name.")

if __name__ == "__main__":
    main()