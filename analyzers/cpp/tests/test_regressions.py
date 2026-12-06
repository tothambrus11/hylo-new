"""Regression tests for the front-end defects of the pilot error analysis
(`pilot/analysis/error-analysis/cpp.md`, case file `cpp/cases.jsonl`). Every test is taken from its real case:
the code is the case's own lines (shortened only where noted), the task id and anchor are given.

Run:  <venv>/bin/python -I -m unittest discover -s analyzers/cpp/tests -v
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CPP = os.path.dirname(HERE)
sys.path.insert(0, CPP)

from cppfe.facts import extract_file, extract  # noqa: E402


def run(src, level="P2", path="t.cpp", sem=None):
    st = {"errors": []}
    sites, funcs, _ = extract_file(path, src.encode() if isinstance(src, str) else src, level, sem, st)
    assert not st["errors"], st["errors"]
    return sites, funcs


def loops_of(o, acc=None):
    """Every loop object (outer and nested) inside facts."""
    acc = [] if acc is None else acc
    if isinstance(o, dict):
        if "induction" in o or ("accesses" in o and "syntax" in o):
            acc.append(o)
        for v in o.values():
            loops_of(v, acc)
    elif isinstance(o, list):
        for v in o:
            loops_of(v, acc)
    return acc


def loop_at(sites, line):
    for s in sites:
        if s["construct"] == "loop":
            if s["anchor"]["line"] == line:
                return s, s["loop"]
            for lp in loops_of(s["loop"]):
                if (lp.get("anchor") or {}).get("line") == line:
                    return s, lp
    raise AssertionError(f"no loop at line {line}")


def chain_at(sites, line, token=None):
    xs = [s for s in sites if s["construct"] == "chain" and s["anchor"]["line"] == line and
          (token is None or s["anchor"]["token"] == token)]
    assert xs, f"no chain at line {line} {token}: {[(s['anchor']) for s in sites]}"
    return xs[0]


def value(fact, vid):
    return next(v for v in fact["values"] if v["vid"] == vid)


def by_expr(fact, expr):
    return next(v for v in fact["values"] if v["expr"] == expr)


class FrontEndDefects(unittest.TestCase):
    def test_F_INDVAR_body_local_not_induction(self):
        # T0e9ee3dd6103, venkamikaze/bitriot src/PlayerCharacterEntity.cpp:1205 (shortened)
        src = """#include <map>
struct Node { int location; float cost; };
void f(std::map<float, Node *>& open, Node* child, bool childReplacedOnList) {
        std::map<float, Node *>::iterator openIt;
        for (openIt = open.begin(); openIt != open.end(); ++openIt)
        {
          Node * onOpen = openIt->second;
          if (onOpen->location == child->location)
          {
              open.erase(openIt);
              delete onOpen;
              onOpen = NULL;
              if (childReplacedOnList)
              {
                break;
              }
          }
        }
}
"""
        sites, _ = run(src)
        _, lp = loop_at(sites, 5)
        self.assertEqual([i["name"] for i in lp["induction"]], ["openIt"])
        self.assertNotIn("ivar", lp["exits"][0]["depends"])

    def test_F_INDVAR_fresh_assignment_not_induction(self):
        # Tda4e6294884a, danielknobe/blobbyvolley2 src/input_device/JoystickPool.cpp:40
        src = """void JoystickPool::probeJoysticks()
{
	int numJoysticks = SDL_NumJoysticks();
	SDL_Joystick* lastjoy;
	for(int i = 0; i < numJoysticks; i++)
	{
		lastjoy = SDL_JoystickOpen(i);

		if (lastjoy == NULL)
			continue;

		mJoyMap[SDL_JoystickInstanceID(lastjoy)] = lastjoy;
	}
}
"""
        sites, _ = run(src)
        _, lp = loop_at(sites, 5)
        self.assertEqual([i["name"] for i in lp["induction"]], ["i"])

    def test_F_DPROW_constant_outer_subscript_kept(self):
        # T16782b4a9bae, acm-vit/reverse-coding-2022-solutions Round-2/Medium/Edit-Distance.cpp:40 col 11
        src = """#include <vector>
#include <string>
void solve(std::string a, std::string b, int n1, int n2) {
    std::vector<std::vector<int> > dp(2, std::vector<int>(n1 + 1));
    for (int i = 0; i <= n1; i++)
        dp[0][i] = i;
}
"""
        sites, _ = run(src)
        c = chain_at(sites, 6, "[")
        self.assertEqual(c["anchor"]["col"], 11)
        self.assertEqual(c["chain"]["stages"][0]["args"][0]["index"], {"terms": [], "const": 0, "k": "literal"})

    def test_F_SIZEOF_last_element_and_size_query(self):
        # Td1bb32263d9a, adafruit/adafruit_dps310 Adafruit_DPS310.cpp:510
        src = """void Adafruit_DPS310_Pressure::getSensor(sensor_t *sensor) {
  strncpy(sensor->name, "DPS310", sizeof(sensor->name) - 1);
  sensor->name[sizeof(sensor->name) - 1] = 0;
}
"""
        sites, _ = run(src)
        sub = chain_at(sites, 3, "[")
        self.assertEqual(sub["chain"]["stages"][0]["args"][0]["index"],
                         {"terms": [], "const": -1, "base": "end", "k": "literal"})
        so = [s for s in sites if s["chain"]["stages"][0]["name"] == "sizeof"]
        self.assertEqual(len(so), 2)
        self.assertEqual(so[1]["result"]["use"], "index_expr")

    def test_F_FIELDWRITE_through_back(self):
        # T5ee7c0e27366, google/filament libs/filamentapp/src/MeshAssimp.cpp:879
        src = """void MeshAssimp::processNode(Asset& asset) {
    asset.meshes.push_back(Mesh{});
    asset.meshes.back().offset = asset.indices.size();
}
"""
        sites, _ = run(src)
        c = chain_at(sites, 3, "back")
        st = c["chain"]["stages"][-1]
        self.assertEqual((st["mode"], st["through"]), ("write", "field"))
        self.assertEqual(c["result"]["use"], "assignment_target")

    def test_F_FIELDWRITE_through_subscript(self):
        # T60244b7f4526, libjpeg-turbo/libjpeg-turbo fuzz/transform.cc:115
        src = """int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
  tjtransform transforms[2];
  transforms[0].r.h = (width + 1) / 2;
  return 0;
}
"""
        sites, _ = run(src)
        st = chain_at(sites, 3, "[")["chain"]["stages"][0]
        self.assertEqual((st["mode"], st["through"]), ("write", "field"))

    def test_F_ADDROF_raw_view(self):
        # T71a7f4978c1d, hdfgroup/hdf5 c++/test/trefer.cpp:160 col 35
        src = """static void test_reference_params() {
    hobj_ref_t *wbuf = new hobj_ref_t[SPACE1_DIM1];
        try {
            file1->reference(&wbuf[0], "/Group1/Dataset1", H5R_DATASET_REGION);
        }
        catch (ReferenceException &E) {
        }
}
"""
        sites, _ = run(src)
        c = chain_at(sites, 4)
        st = c["chain"]["stages"][0]
        self.assertEqual((st["name"], st["syntax"]), ("&", "operator"))
        self.assertEqual(c["anchor"]["col"], 35)
        self.assertEqual(value(c, st["receiver"])["expr"], "wbuf")

    def test_F_TEMPTYPE_temporary_string(self):
        # Tbf5e359968f5, danielknobe/blobbyvolley2 src/RenderManager.cpp:224
        src = """int RenderManager::getNextFontIndex(std::string::const_iterator& iter) {
	int index = 0;
	char testChar = *iter;
		if (testChar == std::string("\\xc3\\xa7")[1])
			index = 12; // Map to C
	return index;
}
"""
        sites, _ = run(src)
        c = chain_at(sites, 4, "[")
        tys = value(c, c["chain"]["stages"][0]["receiver"])["types"]
        self.assertEqual(tys[0]["canonical"], "std::string")

    def test_F_TEMPTYPE_braced_list(self):
        # Tf898c44a3da9, libeigen/eigen contrib/test/autodiff.cpp:675 (unsupported/test in later versions)
        src = """void test_autodiff_structured_zero_scale() {
  for (Index n : {4, 24}) {
    VectorType result(n);
  }
}
"""
        sites, _ = run(src)
        s, _ = loop_at(sites, 2)
        t = by_expr(s, "{4, 24}")["types"][0]
        self.assertEqual((t["canonical"], t["extent"]), ("std::initializer_list<int>", 2))

    def test_F_SAMEFILE_template_member_after_bare_macro(self):
        # T2366d973deb1, artem-ogre/cdt CDT/include/Triangulation.hpp:2140 (a bare macro line before
        # `namespace CDT {` made tree-sitter swallow the file; shortened)
        src = """#include <vector>
CDT_ENSURE_PRECISE_MATH_FOR_CONSTRUCTIONS

namespace CDT
{
template <typename T, typename TNearPointLocator>
void Triangulation<T, TNearPointLocator>::triangulatePseudoPolygonIteration(
    const std::vector<VertInd>& poly,
    std::vector<TriInd>& trianglesToReuse)
{
        const TriInd iNext = trianglesToReuse.back();
        trianglesToReuse.pop_back();
}
}
"""
        sites, _ = run(src)
        c = chain_at(sites, 12, "pop_back")
        t = value(c, c["chain"]["stages"][0]["receiver"])["types"][0]
        self.assertEqual(t["canonical"], "std::vector<TriInd>")

    def test_F_SAMEFILE_member_chain(self):
        # T33f79fe7ef03, boostorg/filesystem include/boost/filesystem/directory.hpp:2141 (shortened; the member
        # is declared inside an #if branch of the class body)
        src = """#include <vector>
namespace detail {
struct recur_dir_itr_imp
{
    using element_type = directory_iterator;
    std::vector< element_type > m_stack;
};
}
class recursive_directory_iterator
{
public:
    file_status status() const
    {
        return m_imp->m_stack.back()->status();
    }
private:
#if !defined(BOOST_FILESYSTEM_DOXYGEN)
    boost::intrusive_ptr< detail::recur_dir_itr_imp > m_imp;
#endif
};
"""
        sites, _ = run(src)
        c = chain_at(sites, 14, "back")
        t = by_expr(c, "m_imp->m_stack")["types"][0]
        self.assertTrue(t["canonical"].startswith("std::vector<"))

    def test_F_SINK_append_chosen_by_elements(self):
        # T7ea2c6a38acd, acm-vit/reverse-coding-2022-solutions Round-1/Twos-Complement.cpp:45 (shortened)
        src = """#include <string>
std::string addBinary(std::string A, std::string B) {
    std::string res;
    char carry = '0';
    for (int i = A.length() - 1; i >= 0; i--) {
        if (A[i] == '1' && B[i] == '1') {
            if (carry == '1')
                res.push_back('1'), carry = '1';
            else
                res.push_back('0'), carry = '1';
        }
    }
    return res;
}
"""
        sites, _ = run(src)
        s, lp = loop_at(sites, 5)
        calls = [c for c in lp.get("calls", []) if c["name"] == "push_back"]
        self.assertEqual(len(calls), 2)
        self.assertEqual(value(s, calls[0]["value"])["expr"], "res")

    def test_F_NEWARR_and_F_INDEXNORM_invariant_offset(self):
        # T9784a0341b51, hdfgroup/hdf5 c++/test/dsets.cpp:613 (allocation at :192; shortened)
        src = """static void test_compression(H5File &file) {
    auto points = new int[100][200];
    const hsize_t hs_size[2]   = {4, 50};
    const hsize_t hs_offset[2] = {7, 30};
    hsize_t i, j;
        for (i = 0; i < hs_size[0]; i++) {
            for (j = 0; j < hs_size[1]; j++) {
                points[hs_offset[0] + i][hs_offset[1] + j] = rand();
            }
        }
}
"""
        sites, _ = run(src)
        s, lp = loop_at(sites, 6)
        t = by_expr(s, "points")["types"][0]
        self.assertEqual((t["canonical"], t["extent"]), ("int[100][200]", 100))
        acc = lp["accesses"][0]
        self.assertEqual(acc["index"]["terms"], [{"ivar": "i", "coef": 1}])
        self.assertEqual(acc["index"]["x_invariant_offset"], ["hs_offset[0]"])

    def test_F_INDEXNORM_modulo_and_erase_position(self):
        # Tc70b7f2d5544, mbu-team/openmbu engine/lib/assimp/code/AssetLib/IFC/IFCBoolean.cpp:529
        src = """#include <vector>
#include <tuple>
void f(std::vector<std::tuple<int, IfcVector3, bool>>& intersections) {
                for (size_t a = 0; intersections.size() > 0 && a < intersections.size() - 1; /**/) {
                    if ((std::get<1>(intersections[a]) - std::get<1>(intersections[(a + 1) % intersections.size()])).SquareLength() < 1e-10)
                        intersections.erase(intersections.begin() + a, intersections.begin() + a + 2);
                    else
                        a++;
                }
}
"""
        sites, _ = run(src)
        s, lp = loop_at(sites, 4)
        wrapped = [a for a in lp["accesses"] if a["index"].get("x_wrap")]
        self.assertEqual(wrapped[0]["index"]["terms"], [{"ivar": "a", "coef": 1}])
        self.assertEqual(wrapped[0]["index"]["const"], 1)
        er = [c for c in lp["calls"] if c["name"] == "erase"][0]
        self.assertEqual(er["position"], {"terms": [{"ivar": "a", "coef": 1}], "const": 0})

    def test_F_PTRCHASE_link_step(self):
        # Td84cbd999d3c, mbu-team/openmbu engine/source/console/consoleObject.cpp:103
        src = """void AbstractClassRep::initialize()
{
    AbstractClassRep* walk;
    for (walk = classLinkList; walk; walk = walk->nextClass)
    {
        walk->mNamespace = Con::lookupNamespace(StringTable->insert(walk->getClassName()));
    }
}
"""
        sites, _ = run(src)
        s, lp = loop_at(sites, 4)
        iv = lp["induction"][0]
        self.assertEqual((iv["name"], iv["kind"]), ("walk", "pointer"))
        self.assertEqual(iv["updates"][0]["delta"], 1)
        self.assertEqual(iv["init"]["kind"], "start")
        self.assertEqual(value(s, iv["of"])["expr"], "classLinkList")

    def test_F_PTRCHASE_pointer_cursor_handed_to_calls(self):
        # Tc70e39c5d46e, google/snappy snappy.cc:999 (shortened): `ip` steps through `input`
        src = """char* CompressFragmentDoubleHash(const char* input, size_t input_size, char* op) {
  const char* ip = input;
  const char* ip_limit = input + input_size - 15;
  while (true) {
    uint64_t data = LittleEndian::Load64(ip);
    ip++;
    if (ip > ip_limit) break;
  }
  return op;
}
"""
        sites, _ = run(src)
        s, lp = loop_at(sites, 4)
        iv = [i for i in lp["induction"] if i["name"] == "ip"][0]
        self.assertEqual(iv["kind"], "pointer")
        self.assertEqual(value(s, iv["of"])["expr"], "input")

    def test_F_ALIAS_cursor_through_cast(self):
        # T91bc4f289ad7, solvespace/solvespace src/util.cpp:53
        src = """char32_t utf8_iterator::operator*()
{
    const uint8_t *it = (const uint8_t*) this->p;
    char32_t result = *it;
    if((result & 0x80) != 0) {
      unsigned int mask = 0x40;
      do {
        result <<= 6;
        unsigned int c = (*++it);
        mask   <<= 5;
        result  += c - 0x80;
      } while((result & mask) != 0);
    }
    return result;
}
"""
        sites, _ = run(src)
        s, lp = loop_at(sites, 7)
        iv = [i for i in lp["induction"] if i["name"] == "it"][0]
        self.assertEqual(value(s, iv["of"])["expr"], "this->p")
        self.assertEqual(lp["accesses"][0]["syntax"], "deref")

    def test_F_ALIAS_table_lookup_is_indirect(self):
        # Te9d623ee0e89, stbrumme/hash-library crc32.cpp:375
        src = """void CRC32::add(const void* data, size_t numBytes)
{
  uint32_t* current = (uint32_t*) data;
  uint32_t crc = ~m_hash;
  while (numBytes >= 8)
  {
    uint32_t one = *current++ ^ crc;
    numBytes -= 8;
  }
  unsigned char* currentChar = (unsigned char*) current;
  while (numBytes--)
    crc = (crc >> 8) ^ crc32Lookup[0][(crc & 0xFF) ^ *currentChar++];
  m_hash = ~crc;
}
"""
        sites, _ = run(src)
        s, lp = loop_at(sites, 11)
        self.assertNotIn("crc", [i["name"] for i in lp["induction"]])
        table = [a for a in lp["accesses"] if a["syntax"] == "subscript"][0]
        self.assertEqual(table["index"], {"indirect": True})
        cur = [i for i in lp["induction"] if i["name"] == "currentChar"][0]
        self.assertEqual(value(s, cur["of"])["expr"], "current")

    def test_F_ALIAS_alias_chain(self):
        # Taefb41123059, pacificbiosciences/angel src/c_ORFscores.cpp:9903 (Cython; shortened)
        src = """static int __Pyx_ParseOptionalKeywords(PyObject *kwds, PyObject **argnames[], PyObject *values[],
    Py_ssize_t num_pos_args)
{
    PyObject *key = 0, *value = 0;
    PyObject*** name;
    PyObject*** first_kw_arg = argnames + num_pos_args;
    while (PyDict_Next(kwds, &pos, &key, &value)) {
        name = first_kw_arg;
        while (*name && (**name != key)) name++;
    }
    return 0;
}
"""
        sites, _ = run(src)
        s, lp = loop_at(sites, 9)
        iv = lp["induction"][0]
        self.assertEqual(value(s, iv["of"])["expr"], "argnames")

    def test_F_ALIAS_body_local_alias_of_induction_variable(self):
        # Td037a2729063, ornladios/adios wrappers/numpy/adios.cpp:23120 (Cython)
        src = """static PyObject *f(struct __pyx_obj *__pyx_v_self, PyObject *__pyx_v_k) {
        __pyx_t_11 = __pyx_v_self->vp->ndim;
        __pyx_t_12 = __pyx_t_11;
        for (__pyx_t_13 = 0; __pyx_t_13 < __pyx_t_12; __pyx_t_13+=1) {
          __pyx_v_d = __pyx_t_13;
          __pyx_t_15 = __Pyx_PyInt_From_uint64_t(((__pyx_v_self->vp->blockinfo[__pyx_t_14]).start[__pyx_v_d]));
        }
}
"""
        sites, _ = run(src)
        s, lp = loop_at(sites, 4)
        self.assertEqual(lp["accesses"][0]["index"]["terms"], [{"ivar": "__pyx_t_13", "coef": 1}])
        self.assertEqual(lp["locals"][0]["name"], "__pyx_v_d")

    def test_F_CALLIDX_call_syntax_element_access(self):
        # Td83341181910, libeigen/eigen test/eigensolver_selfadjoint.cpp:226
        src = """template <typename MatrixType> void selfadjointeigensolver(const MatrixType& m) {
  Matrix<RealScalar, Dynamic, Dynamic> T = tridiag.matrixT();
  if (rows > 2) {
    for (Index i = 0; i < rows; ++i) {
      for (Index j = 0; j < cols; ++j) {
        if (numext::abs(i - j) > 1) {
          VERIFY(numext::is_exactly_zero(T(i, j)));
        }
      }
    }
  }
}
"""
        sites, _ = run(src)
        s, lp = loop_at(sites, 5)
        acc = lp["accesses"][0]
        self.assertEqual(acc["syntax"], "call")
        self.assertEqual(len(acc["subscripts"]), 2)
        self.assertEqual(value(s, acc["value"])["expr"], "T")

    def test_F_PREPROC_statement_split_across_branches(self):
        # T55c6849c2fdc, danielknobe/blobbyvolley2 src/FileSystem.cpp:52 col 22
        src = """FileSystem::FileSystem(const std::string& path)
{
	assert(mFileSystemSingleton == nullptr);
#if (defined __ANDROID__)
	PHYSFS_AndroidInit androidArgv0 = {
		SDL_AndroidGetJNIEnv(),
		SDL_AndroidGetActivity()
	};

	if(PHYSFS_init((char*)&androidArgv0) == 0) {
#else
	if(PHYSFS_init(path.c_str()) == 0) {
#endif
		BOOST_THROW_EXCEPTION(PhysfsInitException(path));
	}
	mFileSystemSingleton = this;
}
"""
        sites, _ = run(src)
        c = chain_at(sites, 12, "c_str")
        self.assertEqual(c["anchor"]["col"], 22)
        self.assertTrue(c["context"]["conditional"])


class SemanticDefects(unittest.TestCase):
    """P3 defects: F-P3MEMBER, F-P3DECAY, F-CONSTIDX (libclang; skipped when unavailable)."""

    @classmethod
    def setUpClass(cls):
        try:
            from cppfe.clangsem import configure
            configure()
            import clang.cindex  # noqa: F401
        except Exception as e:
            raise unittest.SkipTest(f"libclang unavailable: {e}")

    def sem_for(self, files, main):
        from cppfe.clangsem import Semantics
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        for rel, txt in files.items():
            p = os.path.join(d, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as fh:
                fh.write(txt)
        sem = Semantics("P3", [d], sorted(files))
        sem.add_tu(os.path.join(d, main), ["-x", "c++", "-std=c++20", f"-I{d}", "-ferror-limit=0"])
        return sem, files[main]

    def test_F_P3MEMBER_member_of_class_in_header(self):
        # Te32a5741f5ff, endless-sky/endless-sky source/test/Test.cpp:435: `context.callstack.pop_back()`, the
        # class is declared in a header; a missing third-party header in the unit (as in the pilot) must not lose it
        files = {"Test.h": "#include <vector>\n#include <missing_dependency.h>\nstruct Context { std::vector<int> callstack; };\n",
                 "Test.cpp": "#include \"Test.h\"\nvoid step(Context &context) {\n  context.callstack.pop_back();\n}\n"}
        sem, src = self.sem_for(files, "Test.cpp")
        sites, _ = run(src, "P3", "Test.cpp", sem)
        c = chain_at(sites, 3, "pop_back")
        t = [t for t in by_expr(c, "context.callstack")["types"] if t["via"] == "compiler"][0]
        self.assertEqual(t["canonical"], "std::vector<int>")
        self.assertEqual(t["lvl"], "P3")

    def test_F_P3MEMBER_member_when_unit_drops_the_expression(self):
        # T9f9bf6afbad9, ripper37/glul src/GLUL/GUI/Checkbox.cpp:80: an argument of a missing library makes the
        # call invalid; the member's type comes from its declaration
        files = {"VB.h": "#include <list>\nstruct VertexAttrib { int a; };\nstruct Data { std::list<VertexAttrib> pointers; };\n",
                 "C.cpp": "#include \"VB.h\"\n#include <glm/vec4.hpp>\nvoid v() {\n  Data vertexData;\n"
                          "  vertexData.pointers.push_back(VertexAttrib(sizeof(glm::vec4)));\n}\n"}
        sem, src = self.sem_for(files, "C.cpp")
        sites, _ = run(src, "P3", "C.cpp", sem)
        c = chain_at(sites, 5, "push_back")
        t = [t for t in by_expr(c, "vertexData.pointers")["types"] if t["via"] == "compiler"][0]
        self.assertEqual(t["canonical"], "std::list<VertexAttrib>")

    def test_F_P3DECAY_array_not_decayed(self):
        # Tc551afc782bf, libjpeg-turbo/libjpeg-turbo fuzz/decompress_yuv.cc:111: tjPixelSize is an array
        files = {"turbojpeg.h": "static const int tjPixelSize[12] = {3, 3, 4, 4, 4, 4, 1, 4, 4, 4, 4, 4};\n",
                 "d.cc": "#include \"turbojpeg.h\"\nint f(int pf) {\n  return tjPixelSize[pf];\n}\n"}
        sem, src = self.sem_for(files, "d.cc")
        sites, _ = run(src, "P3", "d.cc", sem)
        c = chain_at(sites, 3, "[")
        t = [t for t in by_expr(c, "tjPixelSize")["types"] if t["via"] == "compiler"][0]
        self.assertEqual(t["canonical"], "int[12]")

    def test_F_CONSTIDX_enumerator_from_header(self):
        # T2375206cef77, google/filament filament/src/details/Material.cpp:516: the index is an enumerator
        files = {"c.h": "enum class Spec : int { CONFIG_MAX_INSTANCES = 1 };\nconstexpr int SLOT = 2;\n",
                 "m.cpp": "#include \"c.h\"\n#include <array>\nvoid f(std::array<int, 4>& specializationConstants) {\n"
                          "  specializationConstants[+Spec::CONFIG_MAX_INSTANCES] = 1;\n  specializationConstants[SLOT] = 2;\n}\n"}
        sem, src = self.sem_for(files, "m.cpp")
        sites, _ = run(src, "P3", "m.cpp", sem)
        ix = chain_at(sites, 5, "[")["chain"]["stages"][0]["args"][0]["index"]
        self.assertEqual(ix.get("k"), "constant")


class NewFacts(unittest.TestCase):
    def test_function_facts_and_file_facts(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        os.makedirs(os.path.join(d, "third_party"))
        files = {"a.cpp": "#include <vector>\nint f(std::vector<int>& v) {\n  auto g = [&](int x) { return x; };\n"
                          "  return g(v[0]);\n}\n// comment only\n\nstruct S { void m() {} };\n",
                 "b.c": "int c(void) { return 0; }\n", "h.h": "int k(void);\n", "x.mm": "void m() {}\n",
                 "third_party/v.cpp": "void w() {}\n",
                 "gen.cpp": "// Generated by Cython 0.29.13\nvoid z() {}\n"}
        for rel, txt in files.items():
            with open(os.path.join(d, rel), "w") as fh:
                fh.write(txt)
        out, stats = extract(d, "P1", levels=["P1", "P2"])
        p1 = out["P1"]
        run_fact = p1[0]
        self.assertEqual((run_fact["ir_version"], run_fact["repo_has_c_files"]), ("2", True))
        ff = {f["path"]: f for f in p1 if f["fact"] == "file"}
        self.assertEqual(ff["b.c"]["language"], "c")
        self.assertEqual(ff["b.c"]["reason"], "outside_population")
        self.assertEqual(ff["h.h"]["language"], "c")         # .h without C++ token, repository has .c files
        self.assertEqual(ff["x.mm"]["language"], "objcpp")
        self.assertEqual(ff["gen.cpp"]["reason"], "generated_excluded")
        self.assertTrue(ff["third_party/v.cpp"]["x_vendored"])
        self.assertEqual(ff["a.cpp"]["code_lines_rle"], [[1, 5], [8, 1]])
        fn = [f for f in p1 if f["fact"] == "function" and f["path"] == "a.cpp"]
        kinds = sorted((f["kind"], f["outermost"]) for f in fn)
        self.assertEqual(kinds, [("closure", False), ("function", True), ("method", True)])
        lam = [f for f in fn if f["kind"] == "closure"][0]
        self.assertEqual(lam["parent"], [f for f in fn if f["name"] == "f"][0]["id"])
        sites = [f for f in p1 if f["fact"] == "site"]
        self.assertTrue(all(s["function"]["id"] in {f["id"] for f in fn} for s in sites))

    def test_size_cap_and_unparsable_file(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        with open(os.path.join(d, "big.cpp"), "w") as fh:
            fh.write("int a;\n" * 200000)                    # above 1 MiB
        with open(os.path.join(d, "bad.cpp"), "wb") as fh:
            fh.write(b"\x00\xff{{{{ for ( ; ; ) [[[[ \xfe" * 50)
        facts, stats = extract(d, "P2")
        ff = {f["path"]: f for f in facts if f["fact"] == "file"}
        self.assertEqual(ff["big.cpp"]["reason"], "size_cap")
        self.assertIn("analysed", ff["bad.cpp"])                  # recorded either way, never a crash

    def test_time_limit_recorded(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        for k in range(3):
            with open(os.path.join(d, f"f{k}.cpp"), "w") as fh:
                fh.write("void f() { for (int i = 0; i < 3; ++i) {} }\n")
        import time
        facts, stats = extract(d, "P2", deadline=time.time() - 1)
        self.assertTrue(all(f.get("reason") == "time_limit" for f in facts if f["fact"] == "file"))

    def test_status_and_index_kind_facts(self):
        src = """#include <vector>
enum { CENTER = 2 };
struct Box { std::vector<int> items; };
int f(std::vector<int>& v, Box& b, int k) {
  for (int x : v) {}
  std::sort(v.begin(), v.end());
  int a = v[CENTER] + v[k] + v[0] + other[1];
  return helper(b.items);
}
int helper(const std::vector<int>& w) { return w.front(); }
"""
        sites, _ = run(src, "P2")
        c = [s for s in sites if s["anchor"]["line"] == 7]
        kinds = [s["chain"]["stages"][0]["args"][0]["index"].get("k") for s in c]
        self.assertEqual(kinds, ["constant", "variable", "literal", "literal"])
        vv = by_expr(c[0], "v")
        self.assertEqual(vv["binding"]["declared_in"], "same_file")
        self.assertEqual(sorted(u["kind"] for u in vv["sequence_uses"]), ["foreach", "int_subscript", "seq_call"])
        self.assertEqual(by_expr(c[3], "other")["binding"]["declared_in"], "not_found")
        self.assertEqual(vv["types"][0]["origin"], "std")


if __name__ == "__main__":
    unittest.main()
