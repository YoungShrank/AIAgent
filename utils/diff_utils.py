import difflib

class DiffUtils:
    @staticmethod
    def get_similarity_ratio(text1: str, text2: str):
        matcher = difflib.SequenceMatcher(None, text1, text2)
        similarity_ratio = matcher.ratio()
        return similarity_ratio

if __name__ == "__main__":
    text1 = "Hello, fsfsafworld!fdfsdafsadfsadfsaffoifsdoiafhsdaf"
    text2 = "Hello, fdsfsafPython!iufohasfoinsafnsafafsdfsidhfsfn"
    similarity_ratio = DiffUtils.get_similarity_ratio(text1, text2)
    print(f"Similarity ratio: {similarity_ratio}")