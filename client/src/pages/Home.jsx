import { useContext, useEffect, useState } from "react";
import {
  FiFolder,
  FiPlus,
  FiArrowLeft,
  FiX,
  FiTrash2,
  FiMessageSquare,
  FiEdit2,
  FiShare2
} from "react-icons/fi";
import { UserContext } from "../context/UserContext";

const Home = () => {
  const {
    state,
    enterFolder,
    goBack,
    createFolder,
    fetchFolders,
    fetchFiles,
    handleFileUpload
  } = useContext(UserContext);

  const [previewFile, setPreviewFile] = useState(null);
  const [previewType, setPreviewType] = useState("");
  const [shareModalOpen, setShareModalOpen] = useState(false);
  const [shareTarget, setShareTarget] = useState(null);
  const [shareEmail, setShareEmail] = useState("");
  const [permission, setPermission] = useState("view");
  const [isFolder, setIsFolder] = useState(false);
  const [aiModalOpen, setAiModalOpen] = useState(false);
  const [aiQuestion, setAiQuestion] = useState("");
  const [aiResponse, setAiResponse] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (state.user?.email) {
      fetchFolders(state.user.email, state.currentPath);
    }
  }, [state.currentPath, state.user]);

  const handleCreateFolder = async () => {
    const folderName = prompt("Enter folder name:");
    if (!folderName) return;
    await createFolder(folderName, state.currentPath);
    fetchFolders(state.user.email, state.currentPath);
  };

  const handleFileClick = (file) => {
    const ext = file.name.split(".").pop().toLowerCase();
    const fileUrl = `http://localhost:8000/api/serve-file/?email=${state.user.email}&path=${state.currentPath.join("/")}&filename=${encodeURIComponent(file.name)}`;
    if (["jpg", "jpeg", "png", "gif", "webp"].includes(ext)) {
      setPreviewType("image");
      setPreviewFile(fileUrl);
    } else if (["mp4", "mov", "avi", "mkv"].includes(ext)) {
      setPreviewType("video");
      setPreviewFile(fileUrl);
    } else if (ext === "pdf") {
      setPreviewType("pdf");
      setPreviewFile(fileUrl);
    } else {
      window.open(fileUrl, "_blank");
    }
  };

  const handleDeleteFolder = async (name) => {
    const confirm = window.confirm(`Are you sure you want to delete "${name}"?`);
    if (!confirm) return;

    try {
      const res = await fetch("http://localhost:8000/api/delete-folder/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          email: state.user.email,
          path: state.currentPath,
          name
        })
      });

      const result = await res.json();
      if (res.ok) {
        fetchFolders(state.user.email, state.currentPath);
        fetchFiles(state.user.email, state.currentPath);
      } else {
        alert("Failed to delete: " + result.error);
      }
    } catch (error) {
      alert("Error deleting file/folder.");
    }
  };

  const handleDeleteFile = async (name) => {
    const confirm = window.confirm(`Are you sure you want to delete "${name}"?`);
    if (!confirm) return;

    try {
      const res = await fetch("http://localhost:8000/api/delete-file/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          email: state.user.email,
          path: state.currentPath,
          name
        })
      });

      const result = await res.json();
      if (res.ok) {
        fetchFolders(state.user.email, state.currentPath);
        fetchFiles(state.user.email, state.currentPath);
      } else {
        alert("Failed to delete: " + result.error);
      }
    } catch (error) {
      alert("Error deleting file/folder.");
    }
  };

  const rename_file = async (old_name) => {
    const new_name = prompt("Enter new name:", old_name);
    if (!new_name || new_name === old_name) return;

    try {
      const res = await fetch("http://localhost:8000/api/rename-file/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: state.user.email,
          path: state.currentPath.join("/"),
          old_name,
          new_name
        })
      });

      const data = await res.json();
      if (res.ok) {
        fetchFolders(state.user.email, state.currentPath);
        fetchFiles(state.user.email, state.currentPath);
      } else {
        alert("Rename failed: " + data.error);
      }
    } catch (err) {
      alert("Rename error: " + err.message);
    }
  };

  const rename_folder = async (old_name) => {
    const new_name = prompt("Enter new name:", old_name);
    if (!new_name || new_name === old_name) return;

    try {
      const res = await fetch("http://localhost:8000/api/rename-folder/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: state.user.email,
          path: state.currentPath.join("/"),
          old_name,
          new_name
        })
      });

      const data = await res.json();
      if (res.ok) {
        fetchFolders(state.user.email, state.currentPath);
        fetchFiles(state.user.email, state.currentPath);
      } else {
        alert("Rename failed: " + data.error);
      }
    } catch (err) {
      alert("Rename error: " + err.message);
    }
  };

  const openShareModal = (item, folder) => {
    setShareTarget(item);
    setIsFolder(folder);
    setShareModalOpen(true);
  };

  const share_file = async () => {
    if (!shareEmail) return alert("Please enter email");

    const name = shareTarget.name || shareTarget;

    try {
      const res = await fetch("http://localhost:8000/api/share-file/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          from: state.user.email,
          to: shareEmail,
          path: [...state.currentPath, name],
          name, // added explicitly
          permission
        })
      });
      console.log(res)
      const data = await res.json();
      if (res.ok) {
        alert("File shared successfully");
        setShareModalOpen(false);
        setShareEmail("");
        setPermission("view");
      } else {
        alert("Failed: " + data.error);
      }
    } catch (e) {
      alert("Error: " + e.message);
    }
  };

  const share_folder = async () => {
    if (!shareEmail) return alert("Please enter email");

    const folderName = typeof shareTarget === "string" ? shareTarget : shareTarget.name;

    try {
      const res = await fetch("http://localhost:8000/api/share-folder/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          from: state.user.email,
          to: shareEmail,
          path: state.currentPath,
          name: folderName,
          permission
        })
      });
      const data = await res.json();
      if (res.ok) {
        alert("Folder shared successfully");
        setShareModalOpen(false);
        setShareEmail("");
        setPermission("view");
      } else {
        alert("Failed: " + data.error);
      }
    } catch (e) {
      alert("Error: " + e.message);
    }
  };


  const handleShare = () => {
    if (isFolder) share_folder();
    else share_file();
  };

    const handleAskAI = async () => {
    if (!aiQuestion.trim()) return alert("Please enter a question");
    setLoading(true);
    setAiResponse("");
    try {
      const res = await fetch("http://localhost:8000/api/rag-chat/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          from: state.user.email,
          question: aiQuestion
        })
      });
      const data = await res.json();
      if (res.ok) {
        setAiResponse(data.answer || "No response from AI");
      } else {
        setAiResponse("Error: " + (data.error || "Something went wrong"));
      }
    } catch (e) {
      setAiResponse("Error: " + e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#23234a] to-[#181826] text-white p-0 md:p-8 flex flex-col md:flex-row gap-8">
      {/* Main Drive Section */}
      <div className="flex-1 bg-[#23234a] rounded-2xl shadow-xl p-6 md:p-8 mb-8 md:mb-0">
        {/* Breadcrumbs */}
        <div className="flex items-center gap-4 text-sm mb-6">
          {state.currentPath.length > 0 && (
            <button onClick={goBack} className="flex items-center text-gray-300 hover:text-white transition">
              <FiArrowLeft className="mr-1" /> Back
            </button>
          )}
          <div className="text-gray-400 flex flex-wrap items-center">
            /
            {state.currentPath.map((segment, i) => (
              <span
                key={i}
                className="cursor-pointer text-blue-400 hover:underline mx-1"
                onClick={() => {
                  const newPath = state.currentPath.slice(0, i + 1);
                  fetchFolders(state.user.email, newPath);
                }}
              >
                {segment}/
              </span>
            ))}
          </div>
        </div>

        {/* Actions */}
        <div className="flex flex-wrap gap-4 mb-8">
          <button
            onClick={handleCreateFolder}
            className="bg-gradient-to-r from-blue-600 to-blue-500 hover:from-blue-700 hover:to-blue-600 transition text-white px-5 py-2 rounded-lg flex items-center shadow"
          >
            <FiPlus className="mr-2" /> Create Folder
          </button>
          <label className="cursor-pointer px-5 py-2 bg-gradient-to-r from-green-600 to-green-500 text-white rounded-lg shadow hover:from-green-700 hover:to-green-600 transition">
            Upload File
            <input
              type="file"
              accept=".pdf,.doc,.docx,.png,.jpg,.jpeg,.mp4,.avi,.mov"
              className="hidden"
              onChange={(e) => handleFileUpload(e, state.currentPath, state.user.email, fetchFolders)}
            />
          </label>
        <button
            onClick={() => setAiModalOpen(true)}
            className="bg-gradient-to-r from-purple-600 via-pink-500 to-red-500 animate-pulse hover:scale-105 transition px-5 py-2 rounded-lg flex items-center shadow-lg"
            >
            <FiMessageSquare className="mr-2" /> Ask AI
          </button>

            </div>
        {/* Folders & Files Grid */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-6">
          {state.folders.map((folder, i) => (
            <div
              key={`folder-${i}`}
              className="bg-[#2a2a3c] p-5 rounded-xl hover:bg-[#343450] transition relative group shadow-lg"
            >
              <FiTrash2
                onClick={() => handleDeleteFolder(folder.name)}
                className="absolute top-3 right-3 text-red-400 opacity-0 group-hover:opacity-100 cursor-pointer"
              />
              <FiEdit2
                onClick={() => rename_folder(folder.name)}
                className="absolute top-3 left-3 text-blue-400 opacity-0 group-hover:opacity-100 cursor-pointer"
              />
              <FiShare2
                onClick={() => openShareModal(folder, true)}
                className="absolute bottom-3 right-3 text-green-400 opacity-0 group-hover:opacity-100 cursor-pointer"
              />
              <div onClick={() => enterFolder(folder.name)} className="cursor-pointer flex flex-col items-center">
                <FiFolder className="text-yellow-400 text-5xl mb-3" />
                <div className="text-base font-semibold truncate">{folder.name}</div>
              </div>
            </div>
          ))}

          {state.files.map((file, i) => {
            const ext = file.name.split(".").pop().toLowerCase();
            const isImage = ["jpg", "jpeg", "png", "gif", "webp"].includes(ext);
            const isVideo = ["mp4", "mov", "avi", "mkv"].includes(ext);
            const isPDF = ext === "pdf";
            const isDoc = ["doc", "docx"].includes(ext);
            const fileUrl = `http://localhost:8000/api/serve-file/?email=${state.user.email}&path=${state.currentPath.join("/")}&filename=${encodeURIComponent(file.name)}`;

            return (
              <div
                key={`file-${i}`}
                className="bg-[#2a2a3c] p-5 rounded-xl hover:bg-[#343450] transition relative group shadow-lg"
              >
                <FiTrash2
                  onClick={() => handleDeleteFile(file.name)}
                  className="absolute top-3 right-3 text-red-400 opacity-0 group-hover:opacity-100 cursor-pointer"
                />
                <FiEdit2
                  onClick={() => rename_file(file.name)}
                  className="absolute top-3 left-3 text-blue-400 opacity-0 group-hover:opacity-100 cursor-pointer"
                />
                <FiShare2
                  onClick={() => openShareModal(file.name, false)}
                  className="absolute bottom-3 right-3 text-green-400 opacity-0 group-hover:opacity-100 cursor-pointer"
                />
                <div onClick={() => handleFileClick(file)} className="cursor-pointer flex flex-col items-center">
                  {isImage ? (
                    <img src={fileUrl} alt={file.name} className="h-24 w-24 object-cover rounded mb-3" />
                  ) : isVideo ? (
                    <div className="text-5xl mb-3">🎥</div>
                  ) : isPDF ? (
                    <div className="text-5xl mb-3">📕</div>
                  ) : isDoc ? (
                    <div className="text-5xl mb-3">📄</div>
                  ) : (
                    <div className="text-5xl mb-3">📁</div>
                  )}
                  <div className="text-base font-semibold truncate">{file.name}</div>
                  <div className="text-xs text-gray-400">{(file.size / 1024).toFixed(1)} KB</div>
                </div>
              </div>
            );
          })}

          {state.folders.length === 0 && state.files.length === 0 && (
            <div className="text-gray-400 col-span-full text-center">No folders or files found.</div>
          )}
        </div>
      </div>

      {/* File Preview Modal */}
      {previewFile && (
        <div className="fixed inset-0 bg-black bg-opacity-80 flex justify-center items-center z-50">
          <button
            onClick={() => setPreviewFile(null)}
            className="absolute top-4 right-4 text-white text-3xl hover:text-red-500"
          >
            <FiX />
          </button>
          {previewType === "image" && (
            <img
              src={previewFile}
              alt="Preview"
              className="max-w-full max-h-[90vh] rounded shadow-lg"
            />
          )}
          {previewType === "video" && (
            <video
              src={previewFile}
              controls
              className="max-w-full max-h-[90vh] rounded shadow-lg"
            />
          )}
          {previewType === "pdf" && (
            <iframe
              src={previewFile}
              title="PDF Preview"
              className="max-w-full max-h-[90vh] rounded shadow-lg bg-white"
              style={{ width: "80vw", height: "80vh" }}
            />
          )}
        </div>
      )}

      {/* Share Modal */}
      {shareModalOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-60 flex justify-center items-center z-50">
          <div className="bg-gray-800 text-white p-6 rounded-2xl w-96 shadow-2xl border border-gray-700">
            <h2 className="text-2xl font-semibold mb-4 text-center">
              Share {isFolder ? "Folder" : "File"}
            </h2>
            <input
              type="email"
              placeholder="Recipient's Email"
              className="w-full mb-4 px-4 py-2 bg-gray-700 text-white border border-gray-600 rounded-lg placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
              value={shareEmail}
              onChange={(e) => setShareEmail(e.target.value)}
            />
            <select
              className="w-full mb-6 px-4 py-2 bg-gray-700 text-white border border-gray-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              value={permission}
              onChange={(e) => setPermission(e.target.value)}
            >
              <option value="view">View</option>
              <option value="edit">Edit</option>
            </select>
            <div className="flex justify-end gap-3">
              <button
                className="bg-gray-600 hover:bg-gray-500 text-white px-4 py-2 rounded-lg transition"
                onClick={() => setShareModalOpen(false)}
              >
                Cancel
              </button>
              <button
                className="bg-blue-600 hover:bg-blue-500 text-white px-4 py-2 rounded-lg transition"
                onClick={handleShare}
              >
                Share
              </button>
            </div>
          </div>
        </div>
      )}
       {/* 🔮 AI Chat Modal */}
      {aiModalOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-70 flex justify-center items-center z-50">
          <div className="bg-gray-800 text-white p-6 rounded-2xl w-[90%] md:w-[600px] shadow-2xl border border-gray-700">
            <h2 className="text-2xl font-semibold mb-4 text-center">Ask AI Assistant</h2>

            <textarea
              rows="3"
              placeholder="Type your question..."
              className="w-full mb-4 px-4 py-2 bg-gray-700 text-white border border-gray-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
              value={aiQuestion}
              onChange={(e) => setAiQuestion(e.target.value)}
            />

            <div className="flex justify-end gap-3 mb-4">
              <button
                className="bg-gray-600 hover:bg-gray-500 text-white px-4 py-2 rounded-lg transition"
                onClick={() => {setAiModalOpen(false)}}
              >
                Close
              </button>
              <button
                className="bg-purple-600 hover:bg-purple-500 text-white px-4 py-2 rounded-lg transition"
                onClick={handleAskAI}
                disabled={loading}
              >
                {loading ? "Asking..." : "Ask"}
              </button>
            </div>

            {aiResponse && (
              <div className="bg-gray-900 border border-gray-700 rounded-lg p-4 max-h-60 overflow-y-auto">
                <p className="whitespace-pre-line">{aiResponse}</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );;
};

export default Home;