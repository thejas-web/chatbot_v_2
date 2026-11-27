
import re

from rank_bm25 import BM25Okapi
from langsmith import traceable

from backend.config import TOP_K
import html


class RagRetriever:

    def __init__(self, vector_store, embedding_manager):
        self.vector_store = vector_store
        self.embedding_manager = embedding_manager

        self.bm25_original_docs = []
        self.bm25 = None
        self.bm25_documents = []
        self.bm25_metadata = []
        self.bm25_ids = []

        # Build the keyword index when the retriever is initialized.
        self.refresh_bm25_index()


    def inspect_retrieval(self, query: str, candidate_k: int = 30):

        print("\n" + "=" * 70)
        print("RETRIEVAL INSPECTION")
        print(f"Query: {query}")
        print("=" * 70)

        # 1. VECTOR SEARCH
        query_embedding = self.embedding_manager.embed_query(query)

        if hasattr(query_embedding, "tolist"):
            query_embedding = query_embedding.tolist()

        vector_results = self.vector_store.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(
                candidate_k,
                self.vector_store.collection.count()
            ),
            include=["documents", "metadatas", "distances"]
        )

        print("\n\n========== VECTOR SEARCH TOP RESULTS ==========")

        """for rank, (doc_id, document, metadata, distance) in enumerate(
            zip(
                vector_results["ids"][0],
                vector_results["documents"][0],
                vector_results["metadatas"][0],
                vector_results["distances"][0]
            ),
            start=1
        ):
            print(f"\nRank: {rank}")
            print(f"ID: {doc_id}")
            print(f"Similarity: {1 - distance:.4f}")
            print(f"Title: {metadata.get('title')}")
            print(f"Heading 3: {metadata.get('Header 3')}")
            print(f"Heading 4: {metadata.get('Header 4')}")
            print(f"Content: {document[:400]}")
        """

        # 2. BM25 SEARCH
        
        print("\n\n========== BM25 SEARCH TOP RESULTS ==========")
        """
        if self.bm25 is not None:

            query_tokens = self.tokenize(query)
            bm25_scores = self.bm25.get_scores(query_tokens)

            ranked_indices = sorted(
                range(len(bm25_scores)),
                key=lambda i: bm25_scores[i],
                reverse=True
            )

            for rank, index in enumerate(
                ranked_indices[:candidate_k],
                start=1
            ):
                metadata = self.bm25_metadata[index]

                print(f"\nRank: {rank}")
                print(f"ID: {self.bm25_ids[index]}")
                print(f"BM25 Score: {bm25_scores[index]:.4f}")
                print(f"Title: {metadata.get('title')}")
                print(f"Heading 3: {metadata.get('Header 3')}")
                print(f"Heading 4: {metadata.get('Header 4')}")
                print(f"Content: {self.bm25_docs[index][:400]}")
        """
        # 3. RRF SEARCH
        print("\n\n========== RRF SEARCH TOP RESULTS ==========")
        """
        # Use your existing retrieve method, but request
        # enough results to inspect the combined ranking.
        fused_results = self.retrieve(
            query=query,
            top_k=candidate_k
        )

        for rank, item in enumerate(fused_results, start=1):
            metadata = item["metadata"]

            print(f"\nRank: {rank}")
            print(f"ID: {item['id']}")
            rrf_score = item.get("rrf_score")

            print(
                f"RRF Score: {rrf_score:.6f}"
                if rrf_score is not None
                else "RRF Score: Section-expanded"
            )
            print(f"Title: {metadata.get('title')}")
            print(f"Heading 3: {metadata.get('Header 3')}")
            print(f"Heading 4: {metadata.get('Header 4')}")
            print(f"Content: {item['document'][:400]}")

        print("\n" + "=" * 70)
        print("INSPECTION COMPLETE")
        print("=" * 70)

        """

    @staticmethod
    def tokenize(text: str):
        """
        Tokenize text for BM25.
        Preserve technical terms such as:
        Django REST Framework, Node.js, Next.js, C++, etc.
        """
        return re.findall(r"[\w.+#-]+", text.lower())

    def refresh_bm25_index(self):
        """Load all ChromaDB chunks and build a context-enriched BM25 index."""

        self.bm25_docs = []
        self.bm25_metadata = []
        self.bm25_ids = []
        self.bm25_original_docs = []


        offset = 0
        batch_size = 500

        while True:
            result = self.vector_store.collection.get(
                limit=batch_size,
                offset=offset,
                include=["documents", "metadatas"]
            )

            documents = result.get("documents", [])
            metadatas = result.get("metadatas", [])
            ids = result.get("ids", [])

            if not documents:
                break

            for doc_id, document, metadata in zip(ids, documents, metadatas):
                metadata = metadata or {}

                # Extract useful contextual information
                title = metadata.get("title", "")
                heading_1 = metadata.get("Header 1", "")
                heading_2 = metadata.get("Header 2", "")
                heading_3 = metadata.get("Header 3", "")
                heading_4 = metadata.get("Header 4", "")

                # Build enriched searchable text
                searchable_text = f"""
                Document Title: {title}
                Section: {heading_1}
                Subsection: {heading_2}
                Topic: {heading_3}
                Subtopic: {heading_4}
                Content: {document}
                """

                # Decode escaped HTML entities such as &amp;
                searchable_text = html.unescape(searchable_text)

                self.bm25_original_docs.append(document)
                self.bm25_docs.append(searchable_text)
                self.bm25_metadata.append(metadata)
                self.bm25_ids.append(doc_id)

            offset += len(documents)

            if len(documents) < batch_size:
                break

        # Build BM25 corpus using enriched text
        tokenized_corpus = [
            self.tokenize(document)
            for document in self.bm25_docs
        ]

        if not tokenized_corpus:
            self.bm25 = None
            print("BM25 index is empty. No documents available.")
            return

        self.bm25 = BM25Okapi(tokenized_corpus)

        print(f"BM25 index refreshed: {len(self.bm25_docs)} chunks indexed")


    def normalize_heading(self, heading):
        if not heading:
            return ""

        heading = html.unescape(heading)
        heading = re.sub(r"^H[1-6]:\s*", "", heading, flags=re.IGNORECASE)
        heading = re.sub(r"\s+", " ", heading)

        return heading.strip().lower()


    
    
        
    def get_section_siblings(
        self,
        query: str,
        candidate_results: list,
        initial_results: list,
        max_total_chunks: int = 8
    ):
        """
        Dynamically identify the strongest matching section
        from the candidate pool and retrieve relevant siblings.
        """

        if not candidate_results or not initial_results:
            return []

        # 1. Identify matching sections from the full RRF candidate pool.
        section_scores = {}
        section_counts = {}

        for result in candidate_results:
            metadata = result.get("metadata", {})

            document_id = metadata.get("knowledge_document_id")
            parent_heading = self.normalize_heading(
                metadata.get("Header 3")
            )

            if not document_id or not parent_heading:
                continue

            section_key = (document_id, parent_heading)

            section_scores[section_key] = (
                section_scores.get(section_key, 0)
                + float(result.get("rrf_score") or 0)
            )

            section_counts[section_key] = (
                section_counts.get(section_key, 0) + 1
            )

        # 2. Only consider sections supported by at least 2 candidates.
        eligible_sections = [
            key for key, count in section_counts.items()
            if count >= 2
        ]

        if not eligible_sections:
            print("No eligible section found for expansion.")
            return []

        # 3. Select the strongest matching section.
        best_section = max(
            eligible_sections,
            key=lambda key: section_scores[key]
        )

        print(f"Selected section: {best_section}")
        print(f"Supporting candidates: {section_counts[best_section]}")
        print(f"Combined RRF score: {section_scores[best_section]:.6f}")

        # 4. Track chunks already present in the initial results.
        seen_ids = {
            result.get("id")
            for result in initial_results
        }

        remaining_slots = max_total_chunks - len(initial_results)

        if remaining_slots <= 0:
            return []

        # 5. Calculate BM25 scores for the query.
        query_tokens = self.tokenize(query)

        if not query_tokens or self.bm25 is None:
            return []

        bm25_scores = self.bm25.get_scores(query_tokens)

        # 6. Find all remaining chunks from the selected section.
        candidates = []

        for index, metadata in enumerate(self.bm25_metadata):

            document_id = metadata.get("knowledge_document_id")
            parent_heading = self.normalize_heading(
                metadata.get("Header 3")
            )

            section_key = (document_id, parent_heading)

            if section_key != best_section:
                continue

            chunk_id = self.bm25_ids[index]

            if chunk_id in seen_ids:
                continue

            candidates.append({
                "id": chunk_id,
                "document": self.bm25_original_docs[index],
                "metadata": metadata,
                "similarity_score": None,
                "bm25_score": float(bm25_scores[index]),
                "rrf_score": 0.0,
                "section_expanded": True
            })

        # 7. Rank sibling chunks using BM25.
        candidates.sort(
            key=lambda item: item["bm25_score"],
            reverse=True
        )

        siblings = candidates[:remaining_slots]

        print(f"Section siblings added: {len(siblings)}")
        print(
            f"Total chunks after expansion: "
            f"{len(initial_results) + len(siblings)}"
        )

        return siblings




    @traceable(name="RAG Retrieval")
    def retrieve(
        self,
        query: str,
        top_k: int = TOP_K,
        score_threshold: float = 0.0
    ):

        try:
            collection_count = self.vector_store.collection.count()

            if collection_count == 0:
                return []

            # Number of candidates retrieved independently
            # by vector search and BM25.
            candidate_k = min(
                max(top_k * 5, 30),
                collection_count
            )

            # -----------------------------------
            # 1. VECTOR SEARCH
            # -----------------------------------

            query_embedding = self.embedding_manager.embed_query(query)

            if hasattr(query_embedding, "tolist"):
                query_embedding = query_embedding.tolist()

            vector_results = self.vector_store.collection.query(
                query_embeddings=[query_embedding],
                n_results=candidate_k,
                include=[
                    "documents",
                    "metadatas",
                    "distances"
                ]
            )

            # -----------------------------------
            # 2. BM25 KEYWORD SEARCH
            # -----------------------------------

            bm25_results = []

            if self.bm25 is not None:
                query_tokens = self.tokenize(query)

                if query_tokens:
                    bm25_scores = self.bm25.get_scores(query_tokens)

                    ranked_indices = sorted(
                        range(len(bm25_scores)),
                        key=lambda i: bm25_scores[i],
                        reverse=True
                    )

                    for index in ranked_indices[:candidate_k]:
                        bm25_results.append({
                            "id": self.bm25_ids[index],
                            "document": self.bm25_original_docs[index],
                            "metadata": self.bm25_metadata[index],
                            "bm25_score": float(bm25_scores[index])
                        })

            # -----------------------------------
            # 3. RECIPROCAL RANK FUSION (RRF)
            # -----------------------------------

            rrf_k = 60
            fused_results = {}

            # Add vector search rankings
            if vector_results["ids"] and vector_results["ids"][0]:

                for rank, (doc_id, document, metadata, distance) in enumerate(
                    zip(
                        vector_results["ids"][0],
                        vector_results["documents"][0],
                        vector_results["metadatas"][0],
                        vector_results["distances"][0]
                    ),
                    start=1
                ):

                    fused_results[doc_id] = {
                        "id": doc_id,
                        "document": document,
                        "metadata": metadata or {},
                        "similarity_score": 1 - distance,
                        "bm25_score": None,
                        "rrf_score": 1 / (rrf_k + rank)
                    }

            # Add BM25 rankings
            for rank, item in enumerate(bm25_results, start=1):

                doc_id = item["id"]

                if doc_id in fused_results:
                    fused_results[doc_id]["rrf_score"] += (
                        1 / (rrf_k + rank)
                    )
                    fused_results[doc_id]["bm25_score"] = (
                        item["bm25_score"]
                    )

                else:
                    fused_results[doc_id] = {
                        "id": doc_id,
                        "document": item["document"],
                        "metadata": item["metadata"],
                        "similarity_score": None,
                        "bm25_score": item["bm25_score"],
                        "rrf_score": 1 / (rrf_k + rank)
                    }

            # -----------------------------------
            # 4. SORT FUSED RESULTS
            # -----------------------------------

            ranked_results = sorted(
                fused_results.values(),
                key=lambda item: item["rrf_score"],
                reverse=True
            )

            # -----------------------------------
            # 4. SELECT TOP RRF RESULTS
            # -----------------------------------

            final_results = []
            seen_ids = set()
            seen_content = set()

            for item in ranked_results:

                content_key = item["document"].strip()

                if item["id"] in seen_ids or content_key in seen_content:
                    continue

                seen_ids.add(item["id"])
                seen_content.add(content_key)

                final_results.append(item)

                if len(final_results) >= top_k:
                    break


            # -----------------------------------
            # 5. SECTION-AWARE EXPANSION
            # -----------------------------------

            # Check the broader RRF candidate pool, not just top_k.
            # This helps us detect a relevant parent section even if
            # one of its chunks ranks slightly below the top_k cutoff.

            
            print("\n========== SECTION-AWARE DEBUG ==========")

            for rank, item in enumerate(ranked_results[:candidate_k], start=1):
                metadata = item.get("metadata", {})

                print(
                    f"Rank: {rank} | "
                    f"ID: {item['id']} | "
                    f"Header 3: {metadata.get('Header 3')} | "
                    f"Header 4: {metadata.get('Header 4')}"
                )

            print("=========================================")

            
            # -----------------------------------
            # 5. DYNAMIC SECTION EXPANSION
            # -----------------------------------

            siblings = self.get_section_siblings(
                query=query,
                candidate_results=ranked_results,
                initial_results=final_results,
                max_total_chunks=8
            )

            for sibling in siblings:

                if sibling["id"] in seen_ids:
                    continue

                content_key = sibling["document"].strip()

                if content_key in seen_content:
                    continue

                final_results.append(sibling)

                seen_ids.add(sibling["id"])
                seen_content.add(content_key)


            print(f"RRF results: {min(top_k, len(ranked_results))}")
            print(f"Section siblings added: {len(final_results) - len(seen_ids) + len(siblings) if False else len(siblings)}")
            print(f"Final retrieved chunks: {len(final_results)}")

            print("\n========== FINAL RETRIEVED CONTENT ==========")

            for index, item in enumerate(final_results, start=1):
                metadata = item.get("metadata", {})

                print(f"\nChunk {index}")
                print(f"ID: {item.get('id')}")
                print(f"Header 3: {metadata.get('Header 3')}")
                print(f"Header 4: {metadata.get('Header 4')}")
                print(f"Content: {item.get('document', '')[:500]}")

            print("=============================================")

            return final_results


        except Exception as e:
            print(f"Error during hybrid retrieval: {e}")
            return []



        
'''
class RagRetriever():

    def __init__(self,vector_store, embedding_manager):
        self.vector_store = vector_store
        self.embedding_manager = embedding_manager

    @traceable(name="RAG Retrieval")
    def retrieve(self, query:str,top_k:int = 20,score_threshold:float = 0.0):

        query_embedding = self.embedding_manager.embed_query(query)


        try:

            results = self.vector_store.collection.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=top_k,
                include=["documents", "metadatas", "distances"]
                )

            #print(f"number of results retrieved: {len(results['documents'][0])}")
            #print(f"results: {results}")

            final_results = []
            if results["documents"] and results["documents"][0]:
                documents = results["documents"][0]
                metadatas = results["metadatas"][0]
                distances = results["distances"][0]
                ids = results["ids"][0]

                for i,(document,metadata,distance,id) in enumerate(zip(documents,metadatas,distances,ids)):

                    similarity_score = 1 - distance
                    if similarity_score >= score_threshold:
                        final_results.append({
                            "document": document,
                            "metadata": metadata,
                            "similarity_score": similarity_score,
                            "id": id
                        })
                return final_results
            else:
                print("No results found.")
                return []
        
        except Exception as e:
            print(f"Error during retrieval: {e}")
            return []
        
                

'''