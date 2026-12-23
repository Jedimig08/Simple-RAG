import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

import config
import main


class RetrievalTests(unittest.TestCase):

    def test_retrieve_uses_configured_model_and_top_k(self):
        query_results = {
            "documents": [["note"]],
            "distances": [[0.25]],
        }

        with mock.patch.object(
            main.ollama,
            "embed",
            return_value={"embeddings": [[0.1, 0.2]]},
        ) as embed, mock.patch.object(
            main.collection,
            "query",
            return_value=query_results,
        ) as query:
            retrieved = main.retrieve("question")

        embed.assert_called_once_with(
            model=config.EMBEDDING_MODEL,
            input="question",
        )
        query.assert_called_once_with(
            query_embeddings=[[0.1, 0.2]],
            n_results=config.TOP_K,
            include=["documents", "distances", "metadatas"],
        )
        self.assertEqual(retrieved, [("note", 0.75)])


class ChatTests(unittest.TestCase):

    def test_chat_uses_configured_model_and_limits(self):
        with mock.patch(
            "builtins.input",
            return_value="question",
        ), mock.patch.object(
            main,
            "retrieve",
            return_value=[("note", 0.75)],
        ), mock.patch.object(
            main.ollama,
            "chat",
            return_value=[],
        ) as chat, redirect_stdout(io.StringIO()):
            main.main()

        chat.assert_called_once()
        call = chat.call_args.kwargs
        self.assertEqual(call["model"], config.CHAT_MODEL)
        self.assertEqual(call["options"], {
            "num_ctx": config.CONTEXT_TOKEN_BUDGET,
            "num_predict": config.MAX_ANSWER_TOKENS,
        })


if __name__ == "__main__":
    unittest.main()
