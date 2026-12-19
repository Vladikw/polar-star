import Header from './components/Header';
import BookingForm from './components/BookingForm';
import HotelsSection from './components/HotelsSection';
import BenefitsSection from './components/BenefitsSection';
import Footer from './components/Footer';

export default function App() {
  return (
    <div className="min-h-screen flex flex-col bg-snow text-ink font-body">
      <Header />
      <main className="flex-grow">
        <BookingForm />
        <HotelsSection />
        <BenefitsSection />
      </main>
      <Footer />
    </div>
  );
}