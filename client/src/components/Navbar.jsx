import { Link } from "react-router-dom";

const Navbar = () => {
  const user = JSON.parse(localStorage.getItem("user"))
  return (
    <nav className="bg-gray-900 text-white px-6 py-4 flex justify-between items-center shadow-md">
      <div className="flex items-center space-x-4">
        <Link to="/" className="text-2xl font-bold">
          MyDrive
        </Link>
        <Link to="/shared" className="text-2xl font-bold">
          Shared Files
        </Link>
      </div>
      <div>
        {user ? (
          <span className="text-lg">Welcome, {user.username.toUpperCase()}!</span>
        ) : (
          <span className="text-lg">Welcome, Guest!</span>
        )}
      </div>
      <div className="space-x-4">
        <Link to="/login" className="hover:underline">
          Login
        </Link>
        <Link to="/signup" className="hover:underline">
          Signup
        </Link>
      </div>
    </nav>
  );
};

export default Navbar;
