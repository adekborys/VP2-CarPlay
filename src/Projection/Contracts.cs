using System;

namespace VP2.Projection
{
    // One owner per session. Cancel must wake pending I/O before disposal.
    public interface IUsbTransport : IDisposable
    {
        int Read(byte endpoint, byte[] buffer, int offset, int count);
        int Write(byte endpoint, byte[] buffer, int offset, int count);
        void Cancel();
    }

    public enum Phase { Down, Move, Up, Cancel }
    public interface ITouchSink { void Contact(Phase phase, int x, int y); }
    public interface ITouchSource { void RouteTo(ITouchSink sink); void Release(); }

    public enum Channel { Media, Navigation, Voice }
    public interface IMicrophoneSink { void Capture(byte[] pcm, int count, long timeUs); }
    public interface IAudio : IDisposable
    {
        void Play(Channel channel, byte[] pcm, int count, int rateHz, int channels, long timeUs);
        void SetMicrophone(IMicrophoneSink sink, int rateHz);
    }

    public enum Format { NV12, RGB565 }
    public interface IRenderer : IDisposable
    {
        void Present(byte[] pixels, Format format, int width, int height, int stride, long timeUs);
    }
    public interface IH264Decoder : IDisposable
    {
        void Configure(IRenderer output);
        void Submit(byte[] annexB, int count, long timeUs);
        void Reset();
    }
    public interface ICarPlaySession : ITouchSink, IMicrophoneSink, IDisposable
    {
        void Start(IUsbTransport usb, IH264Decoder video, IAudio audio);
        void Stop();
    }
    public interface IFactoryUi
    {
        bool RequestFocus();
        event EventHandler FocusLost;
        void ReturnToMenu();
    }
}
