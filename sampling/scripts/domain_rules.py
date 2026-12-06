"""Provisional domain labels (design.md section 4.1). Version: rules-v1.

Mechanical, first match wins in PRECEDENCE order. Inputs: a set of registry
category slugs (crates.io only), a set of keywords/topics, and a free-text
description. Returns (domain, rule_id). These labels are used only for implicit
stratification; final labels come from two human labellers.
"""
import re

RULES_VERSION = "rules-v1"

PRECEDENCE = ["fin", "security", "ml", "science", "media", "systems", "data",
              "net", "devtools", "vertical", "core"]

# crates.io category slugs -> domain (prefix match on "::" paths).
CRATES_CATEGORIES = {
    "fin": ["cryptography::cryptocurrencies", "finance"],
    "security": ["cryptography", "authentication", "security"],
    "ml": ["artificial-intelligence", "computer-vision"],
    "science": ["science", "mathematics", "simulation"],
    "media": ["gui", "graphics", "game-development", "game-engines", "games",
              "multimedia", "rendering", "visualization", "accessibility",
              "emulators"],
    "systems": ["embedded", "hardware-support", "os", "no-std::no-alloc",
                "memory-management", "virtualization", "external-ffi-bindings"],
    "data": ["database", "database-implementations", "encoding",
             "parser-implementations", "compression", "filesystem", "caching"],
    "net": ["web-programming", "network-programming", "asynchronous", "email",
            "wasm", "api-bindings"],
    "devtools": ["development-tools", "compilers", "parsing",
                 "command-line-interface", "config", "template-engine",
                 "text-editors"],
    "vertical": ["aerospace", "automotive", "science::robotics",
                 "science::bioinformatics", "science::geo",
                 "command-line-utilities", "internationalization",
                 "localization"],
    "core": ["data-structures", "algorithms", "rust-patterns", "text-processing",
             "concurrency", "no-std", "date-and-time", "value-formatting"],
}
# Science subcategories that are domain applications override "science".
CATEGORY_OVERRIDES = [("science::robotics", "vertical"),
                      ("science::bioinformatics", "science"),
                      ("science::geo", "science")]

# Keyword / description patterns (language-agnostic). Word-boundary regexes.
WORDS = {
    "fin": r"blockchain|crypto-?currenc\w*|bitcoin|ethereum|solana|substrate|"
           r"smart[- ]contracts?|web3|defi|\bnft\b|wallet|trading|finance|"
           r"financial|payments?|accounting|stock market|cosmwasm|polkadot",
    "security": r"cryptograph\w*|encryption|cipher|\btls\b|\bssl\b|signatures?|"
                r"authenticat\w*|oauth|jwt|password|security|"
                r"\baes\b|ed25519|secp256k1|x509|cryptographic hash",
    "ml": r"machine[- ]learning|deep[- ]learning|neural|\bml\b|\bllm\b|"
          r"\bai\b|transformer|tensor|statistic\w*|dataframes?|regression|"
          r"classifier|clustering|\bnlp\b|bayesian|gpt|openai|"
          r"computer vision|probabilistic|likelihood|covariance|estimat\w*|"
          r"\bmle\b|surrogate|gaussian process\w*|kernel methods?|"
          r"reinforcement|embeddings?|autodiff|automatic differentiation",
    "science": r"scientific|numerical|numeric|linear algebra|matri(x|ces)|"
               r"differential equations?|\bode\b|\bpde\b|simulation|physics|"
               r"chemistry|biology|bioinformatics|genom\w*|astronom\w*|"
               r"geospatial|\bgis\b|quantum|optimi[sz]ation|solver|"
               r"finite element|\bfft\b|interpolation|"
               r"polynomial|special functions|mathematic\w*|climate|"
               r"\bhpc\b|\bmpi\b|\bgpu\b|cuda|sparse|simulat\w*|geometr\w*|\bmath\b|"
               r"ecolog\w*|biodivers\w*|cosmolog\w*|astrophys\w*|control[- ]systems?|"
               r"dynamical|stochastic|monte[- ]carlo|combinatori\w*|topolog\w*|"
               r"chemical|molecul\w*|protein\w*|neuro\w*|seism\w*|ocean\w*|"
               r"atmospher\w*|quadrature|eigen\w*|einstein|tensors?|equations?|"
               r"spectral|wavelets?|signal processing|fluid|mechanics|lattice|"
               r"crystal\w*|materials?|epidemi\w*|econom\w*",
    "media": r"\bgui\b|\bui\b|user interface|widgets?|swiftui|uikit|appkit|"
             r"graphics|render\w*|opengl|vulkan|metal|wgpu|shader|\bgame\w*|"
             r"bevy|audio|video|image|images|photo|camera|animation|plot\w*|"
             r"visuali[sz]\w*|charts?|font|svg|color|colour|music|midi|sound|"
             r"terminal ui|\btui\b|makie|emulator",
    "systems": r"embedded|microcontroller|firmware|\bhal\b|kernel|operating "
               r"system|\bos\b|driver|bare[- ]metal|\barm\b|cortex|riscv|"
               r"risc-v|stm32|esp32|nrf\d+|\bffi\b|bindings to|syscall|"
               r"allocator|hardware|\busb\b|bluetooth|serial port|"
               r"virtuali[sz]ation|hypervisor|\bwasi?\b|linux|windows api|"
               r"posix|\bsys\b",
    "data": r"database|\bsql\b|sqlite|postgres\w*|mysql|redis|mongodb|"
            r"key[- ]value|storage|serializ\w*|serialis\w*|deserializ\w*|"
            r"\bjson\b|\byaml\b|\btoml\b|\bxml\b|\bcsv\b|protobuf|msgpack|"
            r"parquet|arrow|compression|compress|zip|gzip|encoding|decoding|"
            r"base64|file format|codable|core data|persistence|\borm\b|cache",
    "net": r"\bhttp\w*|\bweb\b|websocket|server|client|\brest\b|\bapi\b|"
           r"graphql|grpc|\brpc\b|network\w*|\btcp\b|\budp\b|\bdns\b|"
           r"protocol|async|asynchronous|tokio|futures?|cloud|aws|azure|"
           r"kubernetes|docker|microservice|distributed|email|smtp|mqtt|"
           r"vapor|alamofire|urlsession|socket|\bp2p\b|webassembly|browser|"
           r"web\w*|urls?\b|download\w*",
    "devtools": r"compiler|interpreter|parser|lexer|\bast\b|syntax|"
                r"language server|\blsp\b|linter|lint|formatter|build tool|"
                r"\bcargo\b|package manager|testing|\btest\w*|mock\w*|"
                r"benchmark\w*|debug\w*|profil\w*|macro|macros|proc-macro|"
                r"derive|code generation|codegen|\bcli\b|command[- ]line "
                r"(argument|parser|interface)|argument pars\w*|logging|"
                r"\blog\b|tracing|config\w*|template|plugin|xcode|swiftlint|"
                r"documentation|\brepl\b",
    "vertical": r"robot\w*|aerospace|automotive|\bcar\b|vehicle|drone|"
                r"health\w*|medical|clinical|hospital|e-?commerce|shop|"
                r"education|student|logistics|productivity|calendar|"
                r"todo|note[- ]taking|chat|messaging|social|weather|maps?\b|"
                r"travel|fitness|sports?|news|recipe|i18n|locali[sz]ation",
    "core": r"data structures?|collections?|algorithms?|iterators?|"
            r"sequences?|containers?|arrays?|vectors?|strings?|text|unicode|"
            r"utilit(y|ies)|helpers?|extensions?|concurren\w*|threads?|"
            r"\block\w*|atomic|channels?|date|time|duration|\buuid\b|random|"
            r"\brng\b|error handling|errors?|result|option|functional|"
            r"\bno[-_]std\b|traits?|generic\w*|bitset|bitflags|graph|trees?|"
            r"heaps?|queue|hash ?maps?|sort\w*|search|dict\w*|structs?|"
            r"floating[- ]point|\bnan\b|numbers?|integers?|indices|indexing|"
            r"named ?tuples?|enums?|resources?|operators?|interfaces?",
}
WORD_RES = {d: re.compile(r"(?<![\w-])(%s)(?![\w-])" % p, re.I)
            for d, p in WORDS.items()}


def _category_domain(categories):
    if not categories:
        return None, None
    for slug, dom in CATEGORY_OVERRIDES:
        for c in categories:
            if c == slug or c.startswith(slug + "::"):
                return dom, "cat:" + slug
    for dom in PRECEDENCE:
        for pref in CRATES_CATEGORIES.get(dom, []):
            for c in categories:
                if c == pref or c.startswith(pref + "::"):
                    return dom, "cat:" + pref
    return None, None


def split_name(name):
    """'DifferentialEquations.jl' / 'swift-nio-ssl' / 'tokio_util' -> words."""
    if not name:
        return ""
    name = re.sub(r"\.(jl|swift)$", "", name.split("/")[-1])
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", name)
    return re.sub(r"[-_.]+", " ", name)


def label(categories=(), keywords=(), description="", name=""):
    """Return (domain, rule_id). Sources in order: registry categories,
    keywords/topics, description, words of the package name."""
    dom, rid = _category_domain(set(categories or ()))
    if dom:
        return dom, rid
    kw_text = " ".join(k.replace("-", " ") for k in (keywords or ()))
    for source, text in (("kw", kw_text), ("desc", description or ""),
                         ("name", split_name(name))):
        if not text:
            continue
        for d in PRECEDENCE:
            m = WORD_RES[d].search(text)
            if m:
                return d, "%s:%s:%s" % (source, d, m.group(1).lower())
    return "unknown", "none"
