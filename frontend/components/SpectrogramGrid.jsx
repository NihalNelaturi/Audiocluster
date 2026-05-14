import ClusterPlot from "./ClusterPlot";

export default function SpectrogramGrid({ src }) {
  return <ClusterPlot title="Spectrogram Samples" src={src} caption="A quick visual sample of generated log-mel features used by the VAE encoder." />;
}
