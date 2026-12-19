
import Header from './components/Header';
import BookingForm from './components/BookingForm';
import HotelsSection from './components/HotelsSection';
import BenefitsSection from './components/BenefitsSection';
import Footer from './components/Footer';
import RoomsPage from './components/RoomsPage';

export default function App() {
  const isRoomsPage = window.location.pathname === '/rooms';

  return (
    <div className="min-h-screen flex flex-col bg-snow text-ink font-body">
      {isRoomsPage ? (
        <>
          <Header compact />
          <main className="flex-grow">
            <BookingForm compact />
            <RoomsPage />
          </main>
        </>
      ) : (
        <>
          <Header />
          <main className="flex-grow">
            <BookingForm />
            <HotelsSection />
            <BenefitsSection />
          </main>
        </>
      )}
      <Footer />
    </div>
  );
}
